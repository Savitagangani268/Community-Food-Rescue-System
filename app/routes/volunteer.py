from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models.user import User, UserRole
from app.models.listing import FoodListing, ListingStatus
from app.models.request import FoodRequest, RequestStatus
from app.models.delivery import DeliveryTask, DeliveryStatus
from app.utils.decorators import role_required
from app.utils.geo import calculate_distance_km

volunteer_bp = Blueprint('volunteer', __name__)

@volunteer_bp.route('/dashboard')
@login_required
@role_required(UserRole.VOLUNTEER)
def dashboard():
    # Active delivery currently in progress
    active_task = DeliveryTask.query.filter(
        DeliveryTask.volunteer_id == current_user.id,
        DeliveryTask.status.in_([DeliveryStatus.ACCEPTED, DeliveryStatus.IN_TRANSIT])
    ).first()

    # Completed history
    completed_tasks = DeliveryTask.query.filter_by(
        volunteer_id=current_user.id,
        status=DeliveryStatus.DELIVERED
    ).order_by(DeliveryTask.delivered_at.desc()).all()

    total_kg_delivered = sum(
        t.request.requested_quantity for t in completed_tasks if t.request
    )

    # Count pending tasks in the community waiting for a hero
    open_tasks_count = DeliveryTask.query.filter_by(status=DeliveryStatus.PENDING).count()

    return render_template(
        'volunteer/dashboard.html',
        active_task=active_task,
        completed_tasks=completed_tasks,
        total_kg=round(total_kg_delivered, 1),
        open_tasks_count=open_tasks_count
    )

@volunteer_bp.route('/tasks')
@login_required
@role_required(UserRole.VOLUNTEER)
def open_tasks():
    """Available delivery tasks waiting to be accepted by a volunteer."""
    tasks = DeliveryTask.query.filter_by(status=DeliveryStatus.PENDING).order_by(DeliveryTask.created_at.asc()).all()
    
    tasks_with_meta = []
    for t in tasks:
        donor = t.request.listing.donor
        ngo = t.request.ngo
        
        # Distance from donor to NGO
        route_km = calculate_distance_km(
            t.request.listing.latitude, t.request.listing.longitude,
            ngo.latitude, ngo.longitude
        )
        
        # Distance from volunteer to donor pickup
        vol_dist = calculate_distance_km(
            current_user.latitude, current_user.longitude,
            t.request.listing.latitude, t.request.listing.longitude
        )

        tasks_with_meta.append({
            'task': t,
            'route_km': route_km,
            'distance_to_pickup_km': vol_dist
        })

    return render_template('volunteer/tasks.html', tasks=tasks_with_meta)

@volunteer_bp.route('/tasks/<int:task_id>')
@login_required
@role_required(UserRole.VOLUNTEER)
def task_detail(task_id):
    task = DeliveryTask.query.get_or_404(task_id)
    if task.volunteer_id and task.volunteer_id != current_user.id and current_user.role != UserRole.ADMIN:
        flash('This task has been assigned to another volunteer.', 'warning')
        return redirect(url_for('volunteer.tasks'))

    return render_template('volunteer/task_detail.html', task=task)

@volunteer_bp.route('/tasks/<int:task_id>/claim', methods=['POST'])
@login_required
@role_required(UserRole.VOLUNTEER)
def claim_task(task_id):
    task = DeliveryTask.query.get_or_404(task_id)
    if task.status != DeliveryStatus.PENDING:
        flash('This task is no longer available.', 'warning')
        return redirect(url_for('volunteer.open_tasks'))

    task.volunteer_id = current_user.id
    task.status = DeliveryStatus.ACCEPTED
    task.accepted_at = datetime.utcnow()
    db.session.commit()

    flash('You have accepted this rescue mission! Head to the donor location to pick up the food.', 'success')
    return redirect(url_for('volunteer.task_detail', task_id=task.id))

@volunteer_bp.route('/tasks/<int:task_id>/update-status', methods=['POST'])
@login_required
@role_required(UserRole.VOLUNTEER)
def update_status(task_id):
    task = DeliveryTask.query.get_or_404(task_id)
    if task.volunteer_id != current_user.id and current_user.role != UserRole.ADMIN:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('volunteer.dashboard'))

    new_status = request.form.get('status')
    notes = request.form.get('notes', '').strip()

    if new_status == DeliveryStatus.IN_TRANSIT and task.status == DeliveryStatus.ACCEPTED:
        task.status = DeliveryStatus.IN_TRANSIT
        task.picked_up_at = datetime.utcnow()
        task.request.listing.status = ListingStatus.PICKED_UP
        if notes:
            task.delivery_notes = notes
        db.session.commit()
        flash('Status updated: Food picked up! In transit to NGO destination.', 'info')

    elif new_status == DeliveryStatus.DELIVERED and task.status == DeliveryStatus.IN_TRANSIT:
        task.status = DeliveryStatus.DELIVERED
        task.delivered_at = datetime.utcnow()
        if notes:
            task.delivery_notes = (task.delivery_notes or '') + f"\nDelivery: {notes}"
            
        # Update parent listing and request to complete
        task.request.status = RequestStatus.COMPLETED
        task.request.listing.status = ListingStatus.DELIVERED
        db.session.commit()
        flash('🎉 Outstanding work! Food rescue delivery completed successfully. Thank you for your service!', 'success')
        return redirect(url_for('volunteer.dashboard'))

    return redirect(url_for('volunteer.task_detail', task_id=task.id))
