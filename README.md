# SMART DORMITORY

## CS50 Final Project

**Author:** Sharipjonova Munisa
**GitHub Username:** munis-07
**edX Username:** munisa_272
**Location:** Tashkent, Uzbekistan
**Date:** December 7, 2026

## Project Description

Smart Dormitory is a web-based student dormitory management system. It helps administrators manage students, rooms, and accommodation applications. Students can register, log in, view available rooms, apply for accommodation, and manage their profiles.

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Bootstrap

## Features

### Student Features

- Student registration and login
- View available dormitory rooms
- Submit room applications
- View application status
- View personal dashboard
- Edit personal profile
- Change password

### Administrator Features

- Administrator login
- View dashboard statistics
- Manage student accounts
- Search for students
- Edit student information
- Delete student accounts
- Add, edit, and delete rooms
- Approve or reject accommodation applications

## Project Structure

- `app.py` — Main Flask application and routes.
- `dormitory.db` — SQLite database.
- `templates/` — HTML templates for the website pages.
- `static/css/style.css` — Website styling.
- `static/` — Static files such as CSS and JavaScript.

## How to Run

1. Open the project folder in VS Code.

2. Open the terminal.

3. Install the required packages:

   `pip install flask werkzeug`

4. Run the application:

   `python app.py`

5. Open the browser and visit:

   `http://127.0.0.1:5000`

## Database

The application uses SQLite to store student accounts, room information, and accommodation applications. Passwords are stored as hashes.

## Design Decisions

Flask was selected because it provides a simple way to build a Python web application. SQLite was chosen because it is lightweight and suitable for this project. Bootstrap and custom CSS were used to create a clean and responsive interface.

The application separates student and administrator functionality using user roles.

## Video Demonstration

[Watch the Smart Dormitory Video Demo](https://youtu.be/vIxF9A4hnuE)

## Acknowledgments

This project was created as the final project for Harvard University's CS50 course.
