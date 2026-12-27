from datetime import datetime
import math
from app.utils.geo import calculate_distance_km, normalize_city_match

class BaseFoodMatcher:
    """Abstract base class for matching algorithms."""
    def calculate_match_score(self, listing, ngo_user):
        raise NotImplementedError

    def rank_listings_for_ngo(self, ngo_user, listings, limit=10):
        raise NotImplementedError

    def rank_ngos_for_listing(self, listing, ngos, limit=5):
        raise NotImplementedError

class RuleBasedFoodMatcher(BaseFoodMatcher):
    """
    Multi-criteria rule-based recommendation engine.
    Weights:
      - 45% Expiry Urgency (prioritizes food closest to expiring)
      - 35% Proximity / Distance (prioritizes closest donor to NGO)
      - 20% Quantity vs NGO Capacity alignment
    """
    def __init__(self, weight_urgency=0.45, weight_distance=0.35, weight_capacity=0.20):
        self.w_urgency = weight_urgency
        self.w_distance = weight_distance
        self.w_capacity = weight_capacity

    def _calc_urgency_score(self, listing):
        """Calculates normalized score [0, 1] based on time until expiration."""
        if listing.is_expired:
            return 0.0
            
        hours = listing.hours_until_expiry
        if hours <= 3.0:
            return 1.0       # Emergency: expires in under 3h
        elif hours <= 8.0:
            return 0.85      # High urgency
        elif hours <= 24.0:
            return 0.65      # Medium urgency (same day)
        elif hours <= 48.0:
            return 0.40      # Next 2 days
        else:
            return 0.20      # Stable shelf life

    def _calc_distance_score(self, listing, ngo_user):
        """Calculates normalized score [0, 1] based on km distance."""
        dist = calculate_distance_km(
            listing.latitude, listing.longitude,
            ngo_user.latitude, ngo_user.longitude
        )
        
        if dist is not None:
            # Exponential decay: score is ~1.0 at 0km, ~0.6 at 10km, ~0.2 at 30km
            score = math.exp(-dist / 18.0)
            return round(score, 3), dist
            
        # Fallback to city matching if GPS coordinates not provided
        city_score = normalize_city_match(listing.city, ngo_user.city)
        estimated_km = 5.0 if city_score > 0.8 else 30.0
        return city_score, estimated_km

    def _calc_capacity_score(self, listing, ngo_user):
        """Calculates how well listing quantity matches NGO's daily beneficiary volume."""
        capacity = ngo_user.capacity_beneficiaries or 50
        quantity = listing.quantity
        
        # If quantity is within 0.1x to 1.5x of capacity, ideal match
        ratio = quantity / max(1.0, float(capacity))
        if 0.2 <= ratio <= 1.2:
            return 1.0
        elif ratio < 0.2:
            return 0.6  # Can still accept smaller batch
        else:
            return 0.5  # Large batch might require multiple distributors

    def calculate_match_score(self, listing, ngo_user):
        """Returns composite score (0-100) and breakdown details."""
        if listing.is_expired:
            return {
                'total_score': 0.0,
                'distance_km': None,
                'distance_score': 0.0,
                'urgency_score': 0.0,
                'capacity_score': 0.0,
                'urgency_label': 'Expired',
                'recommendation': 'Expired listing cannot be matched.'
            }

        urgency_score = self._calc_urgency_score(listing)
        distance_score, distance_km = self._calc_distance_score(listing, ngo_user)
        capacity_score = self._calc_capacity_score(listing, ngo_user)

        composite = (
            (urgency_score * self.w_urgency) +
            (distance_score * self.w_distance) +
            (capacity_score * self.w_capacity)
        )
        total_score = round(composite * 100.0, 1)

        # Generate human-readable recommendation badge text
        if total_score >= 80:
            rec = "🔥 Exceptional Match (Urgent & Nearby)"
        elif total_score >= 60:
            rec = "⭐ Strong Match"
        elif total_score >= 40:
            rec = "✓ Feasible Match"
        else:
            rec = "ℹ️ Low Priority"

        return {
            'total_score': total_score,
            'distance_km': distance_km,
            'distance_score': round(distance_score * 100, 1),
            'urgency_score': round(urgency_score * 100, 1),
            'capacity_score': round(capacity_score * 100, 1),
            'urgency_label': f"{round(listing.hours_until_expiry, 1)}h left",
            'recommendation': rec
        }

    def rank_listings_for_ngo(self, ngo_user, listings, limit=10):
        """Ranks active listings for an NGO by match score."""
        ranked = []
        for listing in listings:
            if listing.status != 'AVAILABLE' or listing.is_expired:
                continue
            match_data = self.calculate_match_score(listing, ngo_user)
            ranked.append({
                'listing': listing,
                'match': match_data
            })
            
        # Sort descending by match score
        ranked.sort(key=lambda x: x['match']['total_score'], reverse=True)
        return ranked[:limit]

    def rank_ngos_for_listing(self, listing, ngos, limit=5):
        """Ranks NGOs that would best benefit from a newly created listing."""
        ranked = []
        for ngo in ngos:
            if not ngo.is_active:
                continue
            match_data = self.calculate_match_score(listing, ngo)
            ranked.append({
                'ngo': ngo,
                'match': match_data
            })
        ranked.sort(key=lambda x: x['match']['total_score'], reverse=True)
        return ranked[:limit]

class ScikitLearnFoodMatcher(BaseFoodMatcher):
    """
    Pluggable scikit-learn matcher.
    Extracts numerical feature vectors and uses the trained RandomForestRegressor pipeline
    to predict suitability score.
    """
    def __init__(self, model_path="matching_model.joblib"):
        import os
        self.model_path = model_path
        self._fallback = RuleBasedFoodMatcher()
        self.model = None
        if os.path.exists(model_path):
            try:
                import joblib
                self.model = joblib.load(model_path)
            except Exception as e:
                self.model = None

    def extract_features(self, listing, ngo_user):
        """
        Feature vector representation:
        [dist_km, hours_until_expiry, quantity, capacity]
        """
        import numpy as np
        dist = calculate_distance_km(listing.latitude, listing.longitude,
                                     ngo_user.latitude, ngo_user.longitude)
        if dist is None:
            dist = 5.0 if normalize_city_match(listing.city, ngo_user.city) > 0.8 else 25.0
            
        hours = listing.hours_until_expiry
        qty = float(listing.quantity)
        cap = float(ngo_user.capacity_beneficiaries or 50)
        return np.array([[dist, hours, qty, cap]]), dist

    def calculate_match_score(self, listing, ngo_user):
        if listing.is_expired:
            return self._fallback.calculate_match_score(listing, ngo_user)

        if self.model is None:
            return self._fallback.calculate_match_score(listing, ngo_user)

        X, dist = self.extract_features(listing, ngo_user)
        try:
            pred_score = float(self.model.predict(X)[0])
            total_score = round(max(0.0, min(100.0, pred_score)), 1)
        except Exception:
            return self._fallback.calculate_match_score(listing, ngo_user)

        # Recommendation badge
        if total_score >= 80:
            rec = "🔥 ML Predicted Top Match"
        elif total_score >= 60:
            rec = "⭐ ML Recommended Match"
        elif total_score >= 40:
            rec = "✓ Feasible Match"
        else:
            rec = "ℹ️ Lower Priority"

        return {
            'total_score': total_score,
            'distance_km': round(dist, 1) if dist is not None else None,
            'distance_score': round(max(0, 100 - (dist * 2.5)), 1) if dist is not None else 50.0,
            'urgency_score': round(max(0, 100 - (listing.hours_until_expiry * 2)), 1),
            'capacity_score': 85.0,
            'urgency_label': f"{round(listing.hours_until_expiry, 1)}h left",
            'recommendation': rec,
            'engine': 'scikit-learn (RandomForest)'
        }

    def rank_listings_for_ngo(self, ngo_user, listings, limit=10):
        ranked = []
        for listing in listings:
            if listing.status != 'AVAILABLE' or listing.is_expired:
                continue
            match_data = self.calculate_match_score(listing, ngo_user)
            ranked.append({
                'listing': listing,
                'match': match_data
            })
        ranked.sort(key=lambda x: x['match']['total_score'], reverse=True)
        return ranked[:limit]

    def rank_ngos_for_listing(self, listing, ngos, limit=5):
        ranked = []
        for ngo in ngos:
            if not ngo.is_active:
                continue
            match_data = self.calculate_match_score(listing, ngo)
            ranked.append({
                'ngo': ngo,
                'match': match_data
            })
        ranked.sort(key=lambda x: x['match']['total_score'], reverse=True)
        return ranked[:limit]

def get_matching_service(use_ml=False):
    """Factory helper to obtain the active matching service."""
    if use_ml:
        return ScikitLearnFoodMatcher()
    return RuleBasedFoodMatcher()

