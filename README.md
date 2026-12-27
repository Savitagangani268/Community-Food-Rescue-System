# Community Food Rescue System

## About the Project

The Community Food Rescue System is a web-based application designed to reduce food wastage by connecting food donors, NGOs, and volunteers. It helps redistribute surplus food to people who need it.

The platform provides an organized way to manage food donations, requests, matching, and volunteer activities.

## Objectives

- Reduce food wastage.
- Connect food donors with NGOs.
- Help NGOs request available surplus food.
- Support volunteers in food collection and delivery.
- Improve food distribution through an organized digital platform.

## Key Features

- User registration and login.
- Separate dashboards for donors, NGOs, volunteers, and administrators.
- Food listing and donation management.
- NGO food request management.
- Food matching system.
- Volunteer task management.
- Admin dashboard and reports.

## Technologies Used

**Backend:** Python, Flask

**Frontend:** HTML, CSS, JavaScript, Bootstrap (if used)

**Database:** SQLite / MySQL (depending on configuration)

**Machine Learning:** Joblib-based matching model (if used in the application)

**Testing:** Python, Pytest

## Project Structure

```text
community-food-rescue-system/
│
├── app/
│   ├── services/
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   ├── templates/
│   └── utils/
│
├── tests/
├── config.py
├── requirements.txt
├── run.py
├── schema.sql
├── seed.py
├── train_model.py
└── README.md
```

## Installation and Setup

1. Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

2. Open the project folder:

```bash
cd community-food-rescue-system
```

3. Create a virtual environment:

```bash
python -m venv venv
```

4. Activate the virtual environment on Windows:

```bash
venv\Scripts\activate
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

6. Run the application:

```bash
python run.py
```

7. Open the local URL displayed in your terminal.

## Future Enhancements

- Integration with real-time location tracking.
- Mobile-friendly application.
- Improved food matching algorithms.
- Notifications for donors, NGOs, and volunteers.
- Cloud deployment and scalability.

## Project Team

- Savita G Gangani
- Sneha
- Sadhana
- Ranjitha S

## Project Guide

Hina Nazneen

## Project Purpose

Developed as an academic project to promote food donation, reduce food waste, and support community welfare.
