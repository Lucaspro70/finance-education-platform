#!/usr/bin/env python3
"""
Create demo data for Finance Hub Education platform
"""
from database import db
from datetime import datetime, timedelta

def create_demo_data():
    """Create sample data for demonstration"""
    print("Creating demo data...")
    
    # Create a sample school
    school_id = db.create_school(
        name="Lincoln High School",
        district="Lincoln School District",
        city="Springfield",
        state="IL",
        contact_email="info@lincolnhigh.edu"
    )
    
    # Create sample teacher
    teacher_id = db.create_user(
        username="teacher_demo",
        email="teacher@lincolnhigh.edu",
        password="password123",
        first_name="Sarah",
        last_name="Johnson",
        role="teacher",
        school_id=school_id
    )
    
    # Create sample students
    students = []
    student_names = [
        ("Alex", "Smith"),
        ("Emma", "Davis"),
        ("Michael", "Wilson"),
        ("Sophie", "Brown"),
        ("David", "Miller"),
        ("Olivia", "Garcia"),
        ("James", "Martinez"),
        ("Ava", "Anderson")
    ]
    
    for i, (first, last) in enumerate(student_names):
        username = f"student_{first.lower()}"
        student_id = db.create_user(
            username=username,
            email=f"{username}@student.lincolnhigh.edu",
            password="password123",
            first_name=first,
            last_name=last,
            role="student",
            school_id=school_id,
            grade_level=10 + (i % 3)  # Grades 10, 11, 12
        )
        if student_id:
            students.append(student_id)
    
    # Create sample class
    if teacher_id:
        class_id, class_code = db.create_class(
            name="Introduction to Finance",
            teacher_id=teacher_id,
            school_id=school_id,
            description="Learn the fundamentals of investing and personal finance",
            academic_year="2024-2025",
            semester="Fall"
        )
        
        # Enroll students in the class
        for student_id in students:
            db.join_class(student_id, class_code)
        
        # Create sample competition
        start_date = datetime.now()
        end_date = start_date + timedelta(days=30)
        
        competition_id = db.create_competition(
            name="Fall Investment Challenge",
            description="30-day investment competition to test your stock picking skills!",
            class_id=class_id,
            start_date=start_date,
            end_date=end_date,
            starting_balance=10000.0,
            created_by=teacher_id,
            rules={
                'allow_crypto': True,
                'allow_stocks': True,
                'max_position_size': 0.25,
                'trading_fees': 0.01
            }
        )
        
        print(f"Demo data created successfully!")
        print(f"School: Lincoln High School (ID: {school_id})")
        print(f"Teacher: teacher_demo / password123")
        print(f"Class: Introduction to Finance (Code: {class_code})")
        print(f"Students: student_alex, student_emma, etc. / password123")
        print(f"Competition: Fall Investment Challenge (ID: {competition_id})")
        
        return {
            'school_id': school_id,
            'teacher_id': teacher_id,
            'class_id': class_id,
            'class_code': class_code,
            'competition_id': competition_id,
            'student_ids': students
        }
    
    return None

if __name__ == "__main__":
    try:
        demo_data = create_demo_data()
        if demo_data:
            print("\n🎉 Demo data created successfully!")
            print("\nTry logging in with:")
            print("Teacher: teacher_demo / password123")
            print("Student: student_alex / password123")
            print(f"Class Code: {demo_data['class_code']}")
        else:
            print("❌ Failed to create demo data")
    except Exception as e:
        print(f"❌ Error creating demo data: {e}")
