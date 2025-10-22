#!/usr/bin/env python3
"""
Script to add sample data to the finance education database
"""

import sqlite3
from datetime import datetime, timedelta
import sys
import os

# Add the project directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import db

def add_sample_data():
    """Add sample classes, users, and enrollments to the database"""
    conn = db.get_connection()
    cursor = conn.cursor()
    
    try:
        # Add sample teachers
        sample_teachers = [
            ('teacher1', 'password_hash', 'salt123', 'Professor', 'Smith', 'professor.smith@university.edu', 'teacher'),
            ('teacher2', 'password_hash', 'salt456', 'Dr', 'Johnson', 'dr.johnson@university.edu', 'teacher'),
            ('teacher3', 'password_hash', 'salt789', 'Ms', 'Davis', 'ms.davis@university.edu', 'teacher')
        ]
        
        for username, password_hash, salt, first_name, last_name, email, role in sample_teachers:
            try:
                cursor.execute('''INSERT INTO users (username, password_hash, salt, first_name, last_name, email, role)
                                VALUES (?, ?, ?, ?, ?, ?, ?)''', 
                             (username, password_hash, salt, first_name, last_name, email, role))
                print(f"Added teacher: {first_name} {last_name}")
            except sqlite3.IntegrityError:
                print(f"Teacher {username} already exists")
        
        # Add sample students
        sample_students = [
            ('student1', 'password_hash', 'salt111', 'Alice', 'Brown', 'alice.brown@student.edu', 'student'),
            ('student2', 'password_hash', 'salt222', 'Bob', 'Wilson', 'bob.wilson@student.edu', 'student'),
            ('student3', 'password_hash', 'salt333', 'Carol', 'Martinez', 'carol.martinez@student.edu', 'student'),
            ('student4', 'password_hash', 'salt444', 'David', 'Taylor', 'david.taylor@student.edu', 'student'),
            ('student5', 'password_hash', 'salt555', 'Emma', 'Anderson', 'emma.anderson@student.edu', 'student')
        ]
        
        for username, password_hash, salt, first_name, last_name, email, role in sample_students:
            try:
                cursor.execute('''INSERT INTO users (username, password_hash, salt, first_name, last_name, email, role)
                                VALUES (?, ?, ?, ?, ?, ?, ?)''', 
                             (username, password_hash, salt, first_name, last_name, email, role))
                print(f"Added student: {first_name} {last_name}")
            except sqlite3.IntegrityError:
                print(f"Student {username} already exists")
        
        # Get teacher IDs
        cursor.execute("SELECT id FROM users WHERE role = 'teacher'")
        teacher_ids = [row[0] for row in cursor.fetchall()]
        
        if teacher_ids:
            # Add sample classes
            sample_classes = [
                ('Introduction to Finance', 'FINC101', 'Learn the basics of personal and corporate finance', teacher_ids[0]),
                ('Investment Strategies', 'FINC201', 'Advanced investment techniques and portfolio management', teacher_ids[0] if len(teacher_ids) > 0 else teacher_ids[0]),
                ('Stock Market Analysis', 'FINC301', 'Technical and fundamental analysis of stock markets', teacher_ids[1] if len(teacher_ids) > 1 else teacher_ids[0]),
                ('Corporate Finance', 'FINC401', 'Advanced corporate finance and capital structure', teacher_ids[2] if len(teacher_ids) > 2 else teacher_ids[0]),
                ('Behavioral Finance', 'FINC302', 'Psychology of investing and market behavior', teacher_ids[1] if len(teacher_ids) > 1 else teacher_ids[0])
            ]
            
            class_ids = []
            for name, code, description, teacher_id in sample_classes:
                try:
                    cursor.execute('''INSERT INTO classes (name, class_code, description, teacher_id, created_at)
                                    VALUES (?, ?, ?, ?, ?)''', 
                                 (name, code, description, teacher_id, datetime.now()))
                    class_id = cursor.lastrowid
                    class_ids.append(class_id)
                    print(f"Added class: {name} ({code})")
                except sqlite3.IntegrityError:
                    print(f"Class {code} already exists")
                    cursor.execute("SELECT id FROM classes WHERE class_code = ?", (code,))
                    result = cursor.fetchone()
                    if result:
                        class_ids.append(result[0])
            
            # Get student IDs
            cursor.execute("SELECT id FROM users WHERE role = 'student'")
            student_ids = [row[0] for row in cursor.fetchall()]
            
            # Enroll students in classes
            if student_ids and class_ids:
                enrollments = [
                    (student_ids[0], class_ids[0]),  # Alice in Intro to Finance
                    (student_ids[0], class_ids[1]),  # Alice in Investment Strategies
                    (student_ids[0], class_ids[2]),  # Alice in Stock Market Analysis
                    (student_ids[1], class_ids[0]),  # Bob in Intro to Finance
                    (student_ids[1], class_ids[3]),  # Bob in Corporate Finance
                    (student_ids[2], class_ids[1]),  # Carol in Investment Strategies
                    (student_ids[2], class_ids[4]),  # Carol in Behavioral Finance
                    (student_ids[3], class_ids[0]),  # David in Intro to Finance
                    (student_ids[3], class_ids[2]),  # David in Stock Market Analysis
                    (student_ids[4], class_ids[1]),  # Emma in Investment Strategies
                ]
                
                for student_id, class_id in enrollments:
                    try:
                        cursor.execute('''INSERT INTO class_enrollments (student_id, class_id, enrolled_at)
                                        VALUES (?, ?, ?)''', 
                                     (student_id, class_id, datetime.now()))
                        print(f"Enrolled student {student_id} in class {class_id}")
                    except sqlite3.IntegrityError:
                        print(f"Student {student_id} already enrolled in class {class_id}")
            
            # Add some sample competitions
            if class_ids:
                competitions = [
                    ('Spring Trading Challenge', class_ids[0], datetime.now() + timedelta(days=30), 10000, 'active'),
                    ('Stock Picking Contest', class_ids[1], datetime.now() + timedelta(days=14), 5000, 'active'),
                    ('Portfolio Management Challenge', class_ids[2], datetime.now() - timedelta(days=7), 15000, 'completed')
                ]
                
                for name, class_id, end_date, initial_balance, status in competitions:
                    try:
                        cursor.execute('''INSERT INTO competitions (name, class_id, end_date, initial_balance, status, created_at)
                                        VALUES (?, ?, ?, ?, ?, ?)''', 
                                     (name, class_id, end_date, initial_balance, status, datetime.now()))
                        print(f"Added competition: {name}")
                    except sqlite3.IntegrityError:
                        print(f"Competition {name} already exists")
        
        conn.commit()
        print("\nSample data added successfully!")
        
        # Show summary
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'teacher'")
        teacher_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'student'")
        student_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM classes")
        class_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM class_enrollments")
        enrollment_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM competitions")
        competition_count = cursor.fetchone()[0]
        
        print(f"\nDatabase Summary:")
        print(f"Teachers: {teacher_count}")
        print(f"Students: {student_count}")
        print(f"Classes: {class_count}")
        print(f"Enrollments: {enrollment_count}")
        print(f"Competitions: {competition_count}")
        
    except Exception as e:
        conn.rollback()
        print(f"Error adding sample data: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    print("Adding sample data to finance education database...")
    add_sample_data()