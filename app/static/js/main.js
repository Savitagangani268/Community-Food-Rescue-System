// Community Food Rescue - Frontend Interactive Logic

document.addEventListener('DOMContentLoaded', () => {
    // 1. Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            bsAlert.close();
        }, 6000);
    });

    // 2. Role Selector on Register page
    const roleSelect = document.getElementById('roleSelect');
    if (roleSelect) {
        const orgGroup = document.getElementById('organizationGroup');
        const capacityGroup = document.getElementById('capacityGroup');
        const vehicleGroup = document.getElementById('vehicleGroup');

        function updateRoleFields() {
            const val = roleSelect.value;
            if (orgGroup) {
                orgGroup.style.display = (val === 'DONOR' || val === 'NGO') ? 'block' : 'none';
            }
            if (capacityGroup) {
                capacityGroup.style.display = (val === 'NGO') ? 'block' : 'none';
            }
            if (vehicleGroup) {
                vehicleGroup.style.display = (val === 'VOLUNTEER') ? 'block' : 'none';
            }
        }

        roleSelect.addEventListener('change', updateRoleFields);
        updateRoleFields(); // initialize on load
    }

    // 3. Browser Geolocation Helper button
    const geoBtn = document.getElementById('detectLocationBtn');
    if (geoBtn) {
        geoBtn.addEventListener('click', () => {
            if (!navigator.geolocation) {
                alert('Geolocation is not supported by your browser.');
                return;
            }
            geoBtn.disabled = true;
            geoBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Detecting...';

            navigator.geolocation.getCurrentPosition(
                (pos) => {
                    const latInput = document.getElementById('latitude');
                    const lonInput = document.getElementById('longitude');
                    if (latInput) latInput.value = pos.coords.latitude.toFixed(6);
                    if (lonInput) lonInput.value = pos.coords.longitude.toFixed(6);
                    
                    geoBtn.className = 'btn btn-outline-success btn-sm';
                    geoBtn.innerHTML = '<i class="bi bi-check-circle"></i> Coordinates Detected';
                    geoBtn.disabled = false;
                },
                (err) => {
                    alert('Could not obtain location: ' + err.message);
                    geoBtn.disabled = false;
                    geoBtn.innerHTML = '<i class="bi bi-geo-alt"></i> Use Current Location';
                },
                { enableHighAccuracy: true, timeout: 10000 }
            );
        });
    }

    // 4. Real-time Impact Stats Ticker
    const totalKgElem = document.getElementById('liveTotalKg');
    if (totalKgElem) {
        function refreshImpactStats() {
            fetch('/api/impact-stats')
                .then(res => res.json())
                .then(data => {
                    if (totalKgElem) totalKgElem.textContent = Number(data.total_rescued_kg).toLocaleString();
                    const mealsElem = document.getElementById('liveMealsCount');
                    if (mealsElem) mealsElem.textContent = Number(data.meals_served).toLocaleString();
                    const co2Elem = document.getElementById('liveCo2Saved');
                    if (co2Elem) co2Elem.textContent = Number(data.co2_saved_kg).toLocaleString();
                })
                .catch(err => console.debug('Live stats polling skipped:', err));
        }
        // Poll every 30 seconds on index page
        setInterval(refreshImpactStats, 30000);
    }
});
