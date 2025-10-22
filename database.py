import sqlite3
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import hashlib
import secrets

logger = logging.getLogger(__name__)

class EducationalFinanceDB:
    def __init__(self, db_path='finance_education.db'):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        """Get database connection with foreign keys enabled"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Initialize the database with all required tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table (students and teachers)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('student', 'teacher', 'admin')),
                school_id INTEGER,
                grade_level INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (school_id) REFERENCES schools (id)
            )
        ''')
        
        # Schools table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schools (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                district TEXT,
                city TEXT,
                state TEXT,
                country TEXT DEFAULT 'USA',
                contact_email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # Classes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                teacher_id INTEGER NOT NULL,
                school_id INTEGER NOT NULL,
                class_code TEXT UNIQUE NOT NULL,
                academic_year TEXT,
                semester TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (teacher_id) REFERENCES users (id),
                FOREIGN KEY (school_id) REFERENCES schools (id)
            )
        ''')
        
        # Class enrollments
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS class_enrollments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                class_id INTEGER NOT NULL,
                enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (student_id) REFERENCES users (id),
                FOREIGN KEY (class_id) REFERENCES classes (id),
                UNIQUE(student_id, class_id)
            )
        ''')
        
        # Groups table for organizing students within classes
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                class_id INTEGER NOT NULL,
                teacher_id INTEGER NOT NULL,
                budget DECIMAL(15,2) DEFAULT 10000.00,
                max_members INTEGER DEFAULT 5,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (class_id) REFERENCES classes (id),
                FOREIGN KEY (teacher_id) REFERENCES users (id)
            )
        ''')
        
        # Group memberships
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS group_memberships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                group_id INTEGER NOT NULL,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (student_id) REFERENCES users (id),
                FOREIGN KEY (group_id) REFERENCES groups (id),
                UNIQUE(student_id, group_id)
            )
        ''')
        
        # Competitions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS competitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                class_id INTEGER NOT NULL,
                start_date TIMESTAMP NOT NULL,
                end_date TIMESTAMP NOT NULL,
                starting_balance DECIMAL(15,2) DEFAULT 10000.00,
                rules_json TEXT, -- JSON containing competition rules
                status TEXT CHECK (status IN ('planned', 'active', 'completed', 'cancelled')) DEFAULT 'planned',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by INTEGER NOT NULL,
                FOREIGN KEY (class_id) REFERENCES classes (id),
                FOREIGN KEY (created_by) REFERENCES users (id)
            )
        ''')
        
        # Student portfolios for competitions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS student_portfolios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                competition_id INTEGER NOT NULL,
                current_balance DECIMAL(15,2) DEFAULT 10000.00,
                total_invested DECIMAL(15,2) DEFAULT 0.00,
                current_value DECIMAL(15,2) DEFAULT 10000.00,
                profit_loss DECIMAL(15,2) DEFAULT 0.00,
                profit_loss_percent DECIMAL(8,4) DEFAULT 0.00,
                rank_position INTEGER,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES users (id),
                FOREIGN KEY (competition_id) REFERENCES competitions (id),
                UNIQUE(student_id, competition_id)
            )
        ''')
        
        # Investment transactions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                competition_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                asset_type TEXT NOT NULL CHECK (asset_type IN ('stock', 'crypto')),
                transaction_type TEXT NOT NULL CHECK (transaction_type IN ('buy', 'sell')),
                quantity DECIMAL(18,8) NOT NULL,
                price_per_unit DECIMAL(15,2) NOT NULL,
                total_amount DECIMAL(15,2) NOT NULL,
                fees DECIMAL(15,2) DEFAULT 0.00,
                transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notes TEXT,
                FOREIGN KEY (student_id) REFERENCES users (id),
                FOREIGN KEY (competition_id) REFERENCES competitions (id)
            )
        ''')
        
        # Current holdings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS holdings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                competition_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                asset_type TEXT NOT NULL CHECK (asset_type IN ('stock', 'crypto')),
                quantity DECIMAL(18,8) NOT NULL,
                average_cost DECIMAL(15,2) NOT NULL,
                current_price DECIMAL(15,2) DEFAULT 0.00,
                current_value DECIMAL(15,2) DEFAULT 0.00,
                profit_loss DECIMAL(15,2) DEFAULT 0.00,
                profit_loss_percent DECIMAL(8,4) DEFAULT 0.00,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES users (id),
                FOREIGN KEY (competition_id) REFERENCES competitions (id),
                UNIQUE(student_id, competition_id, symbol, asset_type)
            )
        ''')
        
        # Educational content
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS educational_content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content_type TEXT NOT NULL CHECK (content_type IN ('lesson', 'tutorial', 'quiz', 'article')),
                content TEXT NOT NULL, -- HTML or markdown content
                difficulty_level TEXT CHECK (difficulty_level IN ('beginner', 'intermediate', 'advanced')),
                tags TEXT, -- JSON array of tags
                is_published BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Learning progress tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS learning_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                content_id INTEGER NOT NULL,
                progress_percent DECIMAL(5,2) DEFAULT 0.00,
                completed_at TIMESTAMP,
                score DECIMAL(5,2), -- For quizzes
                time_spent INTEGER DEFAULT 0, -- In seconds
                FOREIGN KEY (student_id) REFERENCES users (id),
                FOREIGN KEY (content_id) REFERENCES educational_content (id),
                UNIQUE(student_id, content_id)
            )
        ''')
        
        # Market data cache
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS market_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                asset_type TEXT NOT NULL CHECK (asset_type IN ('stock', 'crypto')),
                price DECIMAL(15,2) NOT NULL,
                change_24h DECIMAL(8,4),
                volume DECIMAL(20,2),
                market_cap DECIMAL(20,2),
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(symbol, asset_type)
            )
        ''')
        
        conn.commit()
        conn.close()
        
        # Insert sample educational content - DISABLED to prevent duplicates
        # self.insert_sample_content()
        
        logger.info("Database initialized successfully")
    
    def insert_sample_content(self):
        """Insert sample educational content"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        sample_content = [
            {
                'title': 'Introduction to Stock Markets',
                'content_type': 'lesson',
                'content': '''
                <h2>What is the Stock Market?</h2>
                <p>The stock market is a collection of markets where shares of publicly-held companies are traded. When you buy stock, you're purchasing a small piece of ownership in a company.</p>
                
                <h3>Key Concepts:</h3>
                <ul>
                    <li><strong>Stock/Share:</strong> A unit of ownership in a company</li>
                    <li><strong>Market Cap:</strong> Total value of all company shares</li>
                    <li><strong>Dividend:</strong> Payment made to shareholders from company profits</li>
                    <li><strong>Bull Market:</strong> Period of rising stock prices</li>
                    <li><strong>Bear Market:</strong> Period of falling stock prices</li>
                </ul>
                
                <h3>Why Do Stock Prices Change?</h3>
                <p>Stock prices fluctuate based on supply and demand, which is influenced by:</p>
                <ul>
                    <li>Company performance and earnings</li>
                    <li>Economic conditions</li>
                    <li>Industry trends</li>
                    <li>Investor sentiment</li>
                    <li>News and events</li>
                </ul>
                ''',
                'difficulty_level': 'beginner',
                'tags': '["stocks", "basics", "market"]'
            },
            {
                'title': 'Understanding Risk and Reward',
                'content_type': 'lesson',
                'content': '''
                <h2>Risk vs. Reward in Investing</h2>
                <p>Every investment carries risk - the possibility of losing money. Generally, investments with higher potential returns also carry higher risk.</p>
                
                <h3>Types of Investment Risk:</h3>
                <ul>
                    <li><strong>Market Risk:</strong> Risk of losses due to overall market decline</li>
                    <li><strong>Company Risk:</strong> Risk specific to individual companies</li>
                    <li><strong>Inflation Risk:</strong> Risk that inflation reduces purchasing power</li>
                    <li><strong>Liquidity Risk:</strong> Risk of not being able to sell quickly</li>
                </ul>
                
                <h3>Risk Management Strategies:</h3>
                <ul>
                    <li><strong>Diversification:</strong> Don't put all eggs in one basket</li>
                    <li><strong>Research:</strong> Understand what you're investing in</li>
                    <li><strong>Time Horizon:</strong> Consider how long you can invest</li>
                    <li><strong>Risk Tolerance:</strong> Know how much loss you can handle</li>
                </ul>
                ''',
                'difficulty_level': 'beginner',
                'tags': '["risk", "reward", "strategy"]'
            },
            {
                'title': 'Introduction to Cryptocurrency',
                'content_type': 'lesson',
                'content': '''
                <h2>What is Cryptocurrency?</h2>
                <p>Cryptocurrency is a digital or virtual currency secured by cryptography. Unlike traditional currencies, cryptocurrencies are typically decentralized and not controlled by any government or central authority.</p>
                
                <h3>Key Features:</h3>
                <ul>
                    <li><strong>Decentralized:</strong> No central authority controls it</li>
                    <li><strong>Blockchain:</strong> Technology that records all transactions</li>
                    <li><strong>Digital:</strong> Exists only in electronic form</li>
                    <li><strong>Cryptographic:</strong> Secured by advanced encryption</li>
                </ul>
                
                <h3>Popular Cryptocurrencies:</h3>
                <ul>
                    <li><strong>Bitcoin (BTC):</strong> The first and most well-known cryptocurrency</li>
                    <li><strong>Ethereum (ETH):</strong> Platform for smart contracts and DeFi</li>
                    <li><strong>Stablecoins:</strong> Cryptocurrencies pegged to stable assets like USD</li>
                </ul>
                
                <h3>Crypto vs. Traditional Investing:</h3>
                <p>Cryptocurrency markets are typically more volatile than traditional stock markets, operating 24/7 and subject to different regulations.</p>
                ''',
                'difficulty_level': 'intermediate',
                'tags': '["cryptocurrency", "blockchain", "digital currency"]'
            }
        ]
        
        for content in sample_content:
            try:
                cursor.execute('''
                    INSERT OR IGNORE INTO educational_content 
                    (title, content_type, content, difficulty_level, tags, is_published)
                    VALUES (?, ?, ?, ?, ?, 1)
                ''', (content['title'], content['content_type'], content['content'], 
                     content['difficulty_level'], content['tags']))
            except Exception as e:
                logger.error(f"Error inserting sample content: {e}")
        
        conn.commit()
        conn.close()
    
    def hash_password(self, password: str) -> Tuple[str, str]:
        """Hash password with salt"""
        salt = secrets.token_hex(16)
        password_hash = hashlib.pbkdf2_hmac('sha256', 
                                          password.encode('utf-8'), 
                                          salt.encode('utf-8'), 
                                          100000)
        return password_hash.hex(), salt
    
    def verify_password(self, password: str, password_hash: str, salt: str) -> bool:
        """Verify password against hash"""
        computed_hash = hashlib.pbkdf2_hmac('sha256',
                                          password.encode('utf-8'),
                                          salt.encode('utf-8'),
                                          100000)
        return computed_hash.hex() == password_hash
    
    def create_user(self, username: str, email: str, password: str, 
                   first_name: str, last_name: str, role: str, 
                   school_id: int = None, grade_level: int = None) -> Optional[int]:
        """Create a new user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            password_hash, salt = self.hash_password(password)
            
            cursor.execute('''
                INSERT INTO users (username, email, password_hash, salt, first_name, 
                                 last_name, role, school_id, grade_level)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (username, email, password_hash, salt, first_name, 
                 last_name, role, school_id, grade_level))
            
            user_id = cursor.lastrowid
            conn.commit()
            logger.info(f"Created user: {username} (ID: {user_id})")
            return user_id
            
        except sqlite3.IntegrityError as e:
            logger.error(f"User creation failed: {e}")
            return None
        finally:
            conn.close()
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """Authenticate user and return user data"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, email, password_hash, salt, first_name, 
                   last_name, role, school_id, grade_level, is_active
            FROM users WHERE username = ? AND is_active = 1
        ''', (username,))
        
        user = cursor.fetchone()
        conn.close()
        
        if user and self.verify_password(password, user['password_hash'], user['salt']):
            # Update last login
            self.update_last_login(user['id'])
            
            return {
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'first_name': user['first_name'],
                'last_name': user['last_name'],
                'role': user['role'],
                'school_id': user['school_id'],
                'grade_level': user['grade_level']
            }
        return None
    
    def update_last_login(self, user_id: int):
        """Update user's last login timestamp"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
        ''', (user_id,))
        
        conn.commit()
        conn.close()
    
    def create_school(self, name: str, district: str = None, city: str = None, 
                     state: str = None, contact_email: str = None) -> int:
        """Create a new school"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO schools (name, district, city, state, contact_email)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, district, city, state, contact_email))
        
        school_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"Created school: {name} (ID: {school_id})")
        return school_id
    
    def create_class(self, name: str, teacher_id: int, school_id: int, 
                    description: str = None, academic_year: str = None, 
                    semester: str = None) -> Tuple[int, str]:
        """Create a new class and return class_id and class_code"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Generate unique class code
        class_code = self.generate_class_code()
        
        cursor.execute('''
            INSERT INTO classes (name, description, teacher_id, school_id, 
                               class_code, academic_year, semester)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (name, description, teacher_id, school_id, class_code, 
             academic_year, semester))
        
        class_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"Created class: {name} (ID: {class_id}, Code: {class_code})")
        return class_id, class_code
    
    def generate_class_code(self) -> str:
        """Generate unique 6-character class code"""
        import random
        import string
        
        while True:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            
            # Check if code already exists
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT id FROM classes WHERE class_code = ?', (code,))
            if not cursor.fetchone():
                conn.close()
                return code
            conn.close()
    
    def join_class(self, student_id: int, class_code: str) -> bool:
        """Join a student to a class using class code"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            logger.info(f"Attempting to join student {student_id} to class with code '{class_code}'")
            
            # Get class ID from code
            cursor.execute('SELECT id FROM classes WHERE class_code = ? AND is_active = 1', (class_code,))
            class_row = cursor.fetchone()
            
            if not class_row:
                logger.warning(f"Class code '{class_code}' not found or inactive")
                conn.close()
                return False
            
            class_id = class_row['id']
            logger.info(f"Found class ID {class_id} for code '{class_code}'")
            
            # Check if already enrolled
            cursor.execute('''
                SELECT id FROM class_enrollments 
                WHERE student_id = ? AND class_id = ? AND is_active = 1
            ''', (student_id, class_id))
            
            if cursor.fetchone():
                logger.warning(f"Student {student_id} already enrolled in class {class_id}")
                conn.close()
                return False
            
            # Insert enrollment
            cursor.execute('''
                INSERT INTO class_enrollments (student_id, class_id)
                VALUES (?, ?)
            ''', (student_id, class_id))
            
            conn.commit()
            logger.info(f"Successfully enrolled student {student_id} in class {class_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error joining class: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def create_competition(self, name: str, description: str, class_id: int, 
                          start_date: datetime, end_date: datetime, 
                          starting_balance: float, created_by: int, 
                          rules: Dict = None) -> int:
        """Create a new competition"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        rules_json = json.dumps(rules) if rules else json.dumps({
            'allow_crypto': True,
            'allow_stocks': True,
            'max_position_size': 0.25,  # 25% max in single position
            'trading_fees': 0.01  # 1% trading fee
        })
        
        cursor.execute('''
            INSERT INTO competitions (name, description, class_id, start_date, 
                                    end_date, starting_balance, rules_json, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, description, class_id, start_date, end_date, 
             starting_balance, rules_json, created_by))
        
        competition_id = cursor.lastrowid
        
        # Create portfolios for all enrolled students
        cursor.execute('''
            SELECT student_id FROM class_enrollments 
            WHERE class_id = ? AND is_active = 1
        ''', (class_id,))
        
        students = cursor.fetchall()
        for student in students:
            cursor.execute('''
                INSERT INTO student_portfolios (student_id, competition_id, current_balance, current_value)
                VALUES (?, ?, ?, ?)
            ''', (student['student_id'], competition_id, starting_balance, starting_balance))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Created competition: {name} (ID: {competition_id}) with {len(students)} participants")
        return competition_id
    
    def get_leaderboard(self, competition_id: int) -> List[Dict]:
        """Get competition leaderboard"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT sp.*, u.first_name, u.last_name, u.username,
                   ROW_NUMBER() OVER (ORDER BY sp.holdings_value DESC) as rank
            FROM student_portfolios sp
            JOIN users u ON sp.student_id = u.id
            WHERE sp.competition_id = ?
            ORDER BY sp.holdings_value DESC
        ''', (competition_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in results]
    
    def create_group(self, name: str, class_id: int, teacher_id: int, budget: float = 10000.00, 
                    max_members: int = 5, description: str = None) -> Optional[int]:
        """Create a new group within a class"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO groups (name, class_id, teacher_id, budget, max_members, description)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (name, class_id, teacher_id, budget, max_members, description))
            
            group_id = cursor.lastrowid
            conn.commit()
            logger.info(f"Created group: {name} (ID: {group_id}) in class {class_id}")
            return group_id
        except Exception as e:
            logger.error(f"Error creating group: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()
    
    def get_class_groups(self, class_id: int) -> List[Dict]:
        """Get all groups in a class"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT g.*, 
                   COUNT(gm.student_id) as member_count,
                   u.first_name as teacher_first_name,
                   u.last_name as teacher_last_name
            FROM groups g
            LEFT JOIN group_memberships gm ON g.id = gm.group_id AND gm.is_active = 1
            JOIN users u ON g.teacher_id = u.id
            WHERE g.class_id = ? AND g.is_active = 1
            GROUP BY g.id
            ORDER BY g.created_at DESC
        ''', (class_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in results]
    
    def add_student_to_group(self, student_id: int, group_id: int) -> bool:
        """Add a student to a group"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # Check if group has space
            cursor.execute('''
                SELECT g.max_members, COUNT(gm.student_id) as current_members
                FROM groups g
                LEFT JOIN group_memberships gm ON g.id = gm.group_id AND gm.is_active = 1
                WHERE g.id = ?
                GROUP BY g.id
            ''', (group_id,))
            
            result = cursor.fetchone()
            if not result:
                return False
            
            max_members, current_members = result
            if current_members >= max_members:
                logger.warning(f"Group {group_id} is full ({current_members}/{max_members})")
                return False
            
            # Add student to group
            cursor.execute('''
                INSERT OR REPLACE INTO group_memberships (student_id, group_id)
                VALUES (?, ?)
            ''', (student_id, group_id))
            
            conn.commit()
            logger.info(f"Added student {student_id} to group {group_id}")
            return True
        except Exception as e:
            logger.error(f"Error adding student to group: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def remove_student_from_group(self, student_id: int, group_id: int) -> bool:
        """Remove a student from a group"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE group_memberships 
                SET is_active = 0 
                WHERE student_id = ? AND group_id = ?
            ''', (student_id, group_id))
            
            conn.commit()
            logger.info(f"Removed student {student_id} from group {group_id}")
            return True
        except Exception as e:
            logger.error(f"Error removing student from group: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def get_group_members(self, group_id: int) -> List[Dict]:
        """Get all members of a group"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT u.id, u.username, u.first_name, u.last_name, u.email,
                   gm.joined_at
            FROM users u
            JOIN group_memberships gm ON u.id = gm.student_id
            WHERE gm.group_id = ? AND gm.is_active = 1
            ORDER BY gm.joined_at
        ''', (group_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in results]
    
    def get_ungrouped_students(self, class_id: int) -> List[Dict]:
        """Get students in a class who are not in any group"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT u.id, u.username, u.first_name, u.last_name, u.email
            FROM users u
            JOIN class_enrollments ce ON u.id = ce.student_id
            WHERE ce.class_id = ? AND ce.is_active = 1
            AND u.id NOT IN (
                SELECT gm.student_id 
                FROM group_memberships gm
                JOIN groups g ON gm.group_id = g.id
                WHERE g.class_id = ? AND gm.is_active = 1 AND g.is_active = 1
            )
            ORDER BY u.first_name, u.last_name
        ''', (class_id, class_id))
        
        results = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in results]
    
    def assign_students_randomly(self, class_id: int, num_groups: int, max_per_group: int = 5) -> List[int]:
        """Randomly assign ungrouped students to groups"""
        import random
        
        # Get ungrouped students
        ungrouped = self.get_ungrouped_students(class_id)
        if not ungrouped:
            return []
        
        # Create groups if needed
        group_ids = []
        for i in range(num_groups):
            group_name = f"Group {i + 1}"
            group_id = self.create_group(group_name, class_id, None, max_members=max_per_group)
            if group_id:
                group_ids.append(group_id)
        
        # Randomly shuffle students
        random.shuffle(ungrouped)
        
        # Assign students to groups round-robin
        for i, student in enumerate(ungrouped):
            group_index = i % len(group_ids)
            self.add_student_to_group(student['id'], group_ids[group_index])
        
        return group_ids

# Global database instance
db = EducationalFinanceDB()
