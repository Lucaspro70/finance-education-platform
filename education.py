from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, flash
from datetime import datetime, timedelta
import logging
from database import db
from functools import wraps
from live_price_updater import live_updater, get_live_price, get_all_live_prices

logger = logging.getLogger(__name__)

# Create blueprint for educational features
education_bp = Blueprint('education', __name__, url_prefix='/education')

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('education.login'))
        return f(*args, **kwargs)
    return decorated_function

def teacher_required(f):
    """Decorator to require teacher role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') not in ['teacher', 'admin']:
            flash('Teacher access required', 'error')
            return redirect(url_for('education.dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@education_bp.route('/')
def index():
    """Educational platform homepage"""
    if 'user_id' in session:
        return redirect(url_for('education.dashboard'))
    return render_template('education/index.html')

@education_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        remember_me = request.form.get('remember_me')
        
        user = db.authenticate_user(username, password)
        if user:
            session.permanent = True  # Make session persist across app restarts
            
            # Set session duration based on "Remember Me" checkbox
            if remember_me:
                # Keep signed in for 30 days
                from datetime import timedelta
                from flask import current_app
                current_app.permanent_session_lifetime = timedelta(days=30)
                session['remember_me'] = True
            else:
                # Default session (1 day)
                from datetime import timedelta
                from flask import current_app
                current_app.permanent_session_lifetime = timedelta(days=1)
                session['remember_me'] = False
            
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['first_name'] = user['first_name']
            session['last_name'] = user['last_name']
            
            duration = "30 days" if remember_me else "1 day"
            flash(f'Welcome back, {user["first_name"]}! (Signed in for {duration})', 'success')
            return redirect(url_for('education.dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('education/login.html')

@education_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        role = request.form['role']
        grade_level = request.form.get('grade_level', type=int)
        
        # Validation
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('education/register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters', 'error')
            return render_template('education/register.html')
        
        # Create user
        user_id = db.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role=role,
            grade_level=grade_level
        )
        
        if user_id:
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('education.login'))
        else:
            flash('Username or email already exists', 'error')
    
    return render_template('education/register.html')

@education_bp.route('/logout')
def logout():
    """User logout"""
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('education.index'))

@education_bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard"""
    user_role = session.get('role')
    user_id = session.get('user_id')
    
    if user_role == 'teacher':
        # Get teacher's classes and statistics
        conn = db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM classes WHERE teacher_id = ?', (user_id,))
        class_count = cursor.fetchone()[0]
        
        cursor.execute('''SELECT COUNT(DISTINCT ce.student_id) 
                         FROM class_enrollments ce 
                         JOIN classes c ON ce.class_id = c.id 
                         WHERE c.teacher_id = ?''', (user_id,))
        student_count = cursor.fetchone()[0]
        
        # Get competitions count for teacher's classes
        cursor.execute('''SELECT COUNT(*) FROM competitions comp
                         JOIN classes c ON comp.class_id = c.id
                         WHERE c.teacher_id = ? AND comp.end_date > datetime('now')''', (user_id,))
        active_competitions = cursor.fetchone()[0]
        
        cursor.execute('''SELECT COUNT(*) FROM competitions comp
                         JOIN classes c ON comp.class_id = c.id
                         WHERE c.teacher_id = ? AND comp.end_date <= datetime('now')''', (user_id,))
        completed_competitions = cursor.fetchone()[0]
        
        # Mock student performance data
        avg_progress = 78.5
        engagement_rate = 85.2
        
        conn.close()
        
        return render_template('education/teacher_dashboard.html', 
                             class_count=class_count,
                             student_count=student_count,
                             active_competitions=active_competitions,
                             completed_competitions=completed_competitions,
                             avg_progress=avg_progress,
                             engagement_rate=engagement_rate)
    
    elif user_role == 'student':
        # Get student's classes and statistics
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Get enrolled classes count
        cursor.execute('''SELECT COUNT(*) FROM class_enrollments 
                         WHERE student_id = ?''', (user_id,))
        class_count = cursor.fetchone()[0]
        
        # Get unique teachers count
        cursor.execute('''SELECT COUNT(DISTINCT c.teacher_id) 
                         FROM class_enrollments ce 
                         JOIN classes c ON ce.class_id = c.id 
                         WHERE ce.student_id = ?''', (user_id,))
        teacher_count = cursor.fetchone()[0]
        
        # Get active competitions count
        cursor.execute('''SELECT COUNT(*) FROM competitions comp
                         JOIN classes c ON comp.class_id = c.id
                         JOIN class_enrollments ce ON c.id = ce.class_id
                         WHERE ce.student_id = ? AND comp.end_date > datetime('now')''', (user_id,))
        active_competitions = cursor.fetchone()[0]
        
        # Get completed competitions count
        cursor.execute('''SELECT COUNT(*) FROM competitions comp
                         JOIN classes c ON comp.class_id = c.id
                         JOIN class_enrollments ce ON c.id = ce.class_id
                         WHERE ce.student_id = ? AND comp.end_date <= datetime('now')''', (user_id,))
        completed_competitions = cursor.fetchone()[0]
        
        # Get real portfolio value from student's portfolio (invested amount)
        cursor.execute('''
            SELECT 
                COALESCE(sp.current_value, 0) as total_portfolio_value,
                COALESCE(sp.holdings_value, 0) as total_holdings_value,
                COALESCE(sp.profit_loss_percent, 0) as portfolio_return_percent
            FROM student_portfolios sp
            JOIN competitions c ON sp.competition_id = c.id
            WHERE sp.student_id = ? AND c.status = 'active'
        ''', (user_id,))
        
        portfolio_data = cursor.fetchone()
        portfolio_value = portfolio_data['total_portfolio_value'] if portfolio_data['total_portfolio_value'] else 0
        portfolio_return = portfolio_data['portfolio_return_percent'] if portfolio_data['portfolio_return_percent'] else 0
        
        # Get recent competitions for display (student-specific)
        cursor.execute('''
            SELECT comp.*, cl.name as class_name, 
                   u.first_name || ' ' || u.last_name as teacher_name
            FROM competitions comp
            JOIN classes cl ON comp.class_id = cl.id
            JOIN users u ON cl.teacher_id = u.id
            JOIN class_enrollments ce ON cl.id = ce.class_id
            WHERE ce.student_id = ? AND ce.is_active = 1 AND comp.status = 'active'
            ORDER BY comp.created_at DESC
            LIMIT 5
        ''', (user_id,))
        recent_competitions = cursor.fetchall()
        
        # Get learning progress (mock data for now)
        learning_progress = 25.5  # percentage completed
        certificates = 0
        
        conn.close()
        
        return render_template('education/student_dashboard.html',
                             class_count=class_count,
                             teacher_count=teacher_count,
                             active_competitions=active_competitions,
                             completed_competitions=completed_competitions,
                             portfolio_value=portfolio_value,
                             portfolio_return=portfolio_return,
                             learning_progress=learning_progress,
                             certificates=certificates,
                             recent_competitions=recent_competitions)
    else:
        return render_template('education/admin_dashboard.html')

@education_bp.route('/analytics')
@login_required
def advanced_analytics():
    """Advanced portfolio analytics dashboard"""
    return render_template('education/advanced_analytics.html')

@education_bp.route('/chat')
@login_required
def live_chat():
    """Live chat interface for students and teachers"""
    return render_template('education/live_chat.html')

@education_bp.route('/notifications')
@login_required
def notifications():
    """User notifications dashboard"""
    return render_template('education/notifications.html')

@education_bp.route('/mobile')
@login_required
def mobile_app():
    """Mobile app information and PWA features"""
    return render_template('education/mobile_app.html')

@education_bp.route('/ai-assistant')
@login_required
def ai_assistant():
    """AI-powered study buddy and learning assistant"""
    return render_template('education/ai_assistant.html')

@education_bp.route('/competitions')
@login_required
def competitions():
    """View class leaderboard"""
    user_id = session['user_id']
    user_role = session['role']
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Get leaderboard data - students ranked by portfolio performance
    if user_role == 'student':
        # Get leaderboard for student's classes
        cursor.execute('''
            SELECT 
                u.first_name,
                u.last_name,
                c.name as class_name,
                COALESCE(sp.current_value, 10000) as portfolio_value,
                COALESCE(sp.current_value - c.starting_balance, 0) as profit_loss,
                COALESCE(((sp.current_value - c.starting_balance) / c.starting_balance * 100), 0) as return_percentage
            FROM class_enrollments ce
            JOIN classes c ON ce.class_id = c.id
            JOIN users u ON ce.student_id = u.id
            LEFT JOIN student_portfolios sp ON ce.student_id = sp.student_id 
                AND sp.competition_id IN (
                    SELECT id FROM competitions WHERE class_id = c.id AND status = 'active'
                )
            WHERE ce.class_id IN (
                SELECT class_id FROM class_enrollments WHERE student_id = ? AND is_active = 1
            ) AND ce.is_active = 1
            ORDER BY portfolio_value DESC
        ''', (user_id,))
    else:
        # Teachers see leaderboard for all their classes
        cursor.execute('''
            SELECT 
                u.first_name,
                u.last_name,
                c.name as class_name,
                COALESCE(sp.current_value, 10000) as portfolio_value,
                COALESCE(sp.current_value - comp.starting_balance, 0) as profit_loss,
                COALESCE(((sp.current_value - comp.starting_balance) / comp.starting_balance * 100), 0) as return_percentage
            FROM classes c
            JOIN class_enrollments ce ON c.id = ce.class_id
            JOIN users u ON ce.student_id = u.id
            LEFT JOIN student_portfolios sp ON ce.student_id = sp.student_id 
                AND sp.competition_id IN (
                    SELECT id FROM competitions WHERE class_id = c.id AND status = 'active'
                )
            LEFT JOIN competitions comp ON c.id = comp.class_id AND comp.status = 'active'
            WHERE c.teacher_id = ? AND ce.is_active = 1
            ORDER BY portfolio_value DESC
        ''', (user_id,))
    
    leaderboard_data = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return render_template('education/competitions.html', 
                         leaderboard_data=leaderboard_data,
                         competitions=[])  # Keep for backward compatibility

@education_bp.route('/leave_class/<int:class_id>', methods=['POST'])
@login_required
def leave_class(class_id):
    """Student leaves a class"""
    if session['role'] != 'student':
        flash('Only students can leave classes', 'error')
        return redirect(url_for('education.dashboard'))
    
    user_id = session['user_id']
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Check if student is enrolled in the class
    cursor.execute('''
        SELECT * FROM class_enrollments 
        WHERE student_id = ? AND class_id = ? AND is_active = 1
    ''', (user_id, class_id))
    
    enrollment = cursor.fetchone()
    if not enrollment:
        flash('You are not enrolled in this class', 'error')
        conn.close()
        return redirect(url_for('education.student_classes'))
    
    # Deactivate the enrollment (soft delete)
    cursor.execute('''
        UPDATE class_enrollments 
        SET is_active = 0
        WHERE student_id = ? AND class_id = ?
    ''', (user_id, class_id))
    
    conn.commit()
    conn.close()
    
    flash('Successfully left the class', 'success')
    return redirect(url_for('education.student_classes'))

@education_bp.route('/delete_class/<int:class_id>', methods=['POST'])
@login_required
def delete_class(class_id):
    """Teacher deletes a class"""
    if session['role'] != 'teacher':
        flash('Only teachers can delete classes', 'error')
        return redirect(url_for('education.dashboard'))
    
    user_id = session['user_id']
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Check if teacher owns the class
    cursor.execute('''
        SELECT * FROM classes 
        WHERE id = ? AND teacher_id = ?
    ''', (class_id, user_id))
    
    class_info = cursor.fetchone()
    if not class_info:
        flash('Class not found or you do not have permission to delete it', 'error')
        conn.close()
        return redirect(url_for('education.teacher_classes'))
    
    # Deactivate the class (soft delete)
    cursor.execute('''
        UPDATE classes 
        SET is_active = 0
        WHERE id = ?
    ''', (class_id,))
    
    # Deactivate all enrollments for this class
    cursor.execute('''
        UPDATE class_enrollments 
        SET is_active = 0
        WHERE class_id = ?
    ''', (class_id,))
    
    # Deactivate all competitions for this class
    cursor.execute('''
        UPDATE competitions 
        SET status = 'cancelled'
        WHERE class_id = ?
    ''', (class_id,))
    
    conn.commit()
    conn.close()
    
    flash('Class and all related data have been deleted', 'success')
    return redirect(url_for('education.teacher_classes'))

@education_bp.route('/competition/<int:competition_id>')
@login_required
def competition_detail(competition_id):
    """View competition details and leaderboard"""
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Get competition info
    cursor.execute('''
        SELECT c.*, cl.name as class_name, u.first_name || ' ' || u.last_name as teacher_name
        FROM competitions c
        JOIN classes cl ON c.class_id = cl.id
        JOIN users u ON cl.teacher_id = u.id
        WHERE c.id = ?
    ''', (competition_id,))
    
    competition = cursor.fetchone()
    if not competition:
        flash('Competition not found', 'error')
        return redirect(url_for('education.competitions'))
    
    # Get leaderboard
    leaderboard = db.get_leaderboard(competition_id)
    
    # Get user's portfolio if student
    user_portfolio = None
    if session['role'] == 'student':
        cursor.execute('''
            SELECT * FROM student_portfolios 
            WHERE student_id = ? AND competition_id = ?
        ''', (session['user_id'], competition_id))
        user_portfolio = cursor.fetchone()
    
    conn.close()
    
    return render_template('education/competition_detail.html', 
                         competition=dict(competition),
                         leaderboard=leaderboard,
                         user_portfolio=dict(user_portfolio) if user_portfolio else None)

@education_bp.route('/trading/<int:competition_id>')
@login_required
def trading_interface(competition_id):
    """Trading interface for students"""
    if session['role'] != 'student':
        flash('Students only', 'error')
        return redirect(url_for('education.dashboard'))
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Verify student is enrolled and competition is active
    cursor.execute('''
        SELECT c.*, sp.current_balance, sp.current_value
        FROM competitions c
        JOIN student_portfolios sp ON c.id = sp.competition_id
        WHERE c.id = ? AND sp.student_id = ? AND c.status = 'active'
    ''', (competition_id, session['user_id']))
    
    competition = cursor.fetchone()
    if not competition:
        flash('Competition not found or not active', 'error')
        return redirect(url_for('education.competitions'))
    
    # Get current holdings
    cursor.execute('''
        SELECT * FROM holdings 
        WHERE student_id = ? AND competition_id = ?
        ORDER BY current_value DESC
    ''', (session['user_id'], competition_id))
    
    holdings = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return render_template('education/trading.html', 
                         competition=dict(competition),
                         holdings=holdings)

@education_bp.route('/api/trade', methods=['POST'])
@login_required
def execute_trade():
    """Execute a trade"""
    if session['role'] != 'student':
        return jsonify({'success': False, 'message': 'Students only'})
    
    data = request.json
    competition_id = data.get('competition_id')
    symbol = data.get('symbol').upper()
    asset_type = data.get('asset_type')
    action = data.get('action')  # 'buy' or 'sell'
    quantity = float(data.get('quantity', 0))
    
    if not all([competition_id, symbol, asset_type, action, quantity > 0]):
        return jsonify({'success': False, 'message': 'Invalid trade data'})
    
    # Get current market price from live data
    current_price = None
    
    if asset_type == 'crypto':
        from utils import get_multiple_crypto_prices
        prices = get_multiple_crypto_prices()
        # Find matching crypto price
        for name, price in prices.items():
            if symbol in name and isinstance(price, (int, float)):
                current_price = price
                break
    else:
        # Get live stock prices
        from app import get_comprehensive_stock_data
        stock_data = get_comprehensive_stock_data()
        for stock in stock_data:
            if stock['symbol'] == symbol:
                current_price = stock['price']
                break
    
    if not current_price or current_price <= 0:
        return jsonify({'success': False, 'message': f'Price not available for {symbol}'})
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    try:
        # Get student portfolio
        cursor.execute('''
            SELECT * FROM student_portfolios 
            WHERE student_id = ? AND competition_id = ?
        ''', (session['user_id'], competition_id))
        
        portfolio = cursor.fetchone()
        if not portfolio:
            return jsonify({'success': False, 'message': 'Portfolio not found'})
        
        total_cost = quantity * current_price
        
        if action == 'buy':
            if portfolio['current_balance'] < total_cost:
                return jsonify({'success': False, 'message': 'Insufficient funds'})
            
            # Update or create holding
            cursor.execute('''
                SELECT * FROM holdings 
                WHERE student_id = ? AND competition_id = ? AND symbol = ? AND asset_type = ?
            ''', (session['user_id'], competition_id, symbol, asset_type))
            
            existing_holding = cursor.fetchone()
            
            if existing_holding:
                # Update existing holding
                new_quantity = existing_holding['quantity'] + quantity
                new_total_cost = (existing_holding['average_cost'] * existing_holding['quantity']) + total_cost
                new_avg_cost = new_total_cost / new_quantity
                
                cursor.execute('''
                    UPDATE holdings 
                    SET quantity = ?, average_cost = ?, current_price = ?, 
                        current_value = ?, last_updated = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (new_quantity, new_avg_cost, current_price, 
                     new_quantity * current_price, existing_holding['id']))
            else:
                # Create new holding
                cursor.execute('''
                    INSERT INTO holdings (student_id, competition_id, symbol, asset_type, 
                                        quantity, average_cost, current_price, current_value)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (session['user_id'], competition_id, symbol, asset_type,
                     quantity, current_price, current_price, total_cost))
            
            # Update portfolio balance
            cursor.execute('''
                UPDATE student_portfolios 
                SET current_balance = current_balance - ?, last_updated = CURRENT_TIMESTAMP
                WHERE student_id = ? AND competition_id = ?
            ''', (total_cost, session['user_id'], competition_id))
        
        elif action == 'sell':
            # Get holding
            cursor.execute('''
                SELECT * FROM holdings 
                WHERE student_id = ? AND competition_id = ? AND symbol = ? AND asset_type = ?
            ''', (session['user_id'], competition_id, symbol, asset_type))
            
            holding = cursor.fetchone()
            if not holding or holding['quantity'] < quantity:
                return jsonify({'success': False, 'message': 'Insufficient shares'})
            
            # Update holding
            new_quantity = holding['quantity'] - quantity
            if new_quantity == 0:
                cursor.execute('DELETE FROM holdings WHERE id = ?', (holding['id'],))
            else:
                cursor.execute('''
                    UPDATE holdings 
                    SET quantity = ?, current_value = ?, last_updated = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (new_quantity, new_quantity * current_price, holding['id']))
            
            # Update portfolio balance
            cursor.execute('''
                UPDATE student_portfolios 
                SET current_balance = current_balance + ?, last_updated = CURRENT_TIMESTAMP
                WHERE student_id = ? AND competition_id = ?
            ''', (total_cost, session['user_id'], competition_id))
        
        # Record transaction
        cursor.execute('''
            INSERT INTO transactions (student_id, competition_id, symbol, asset_type, 
                                    transaction_type, quantity, price_per_unit, total_amount)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (session['user_id'], competition_id, symbol, asset_type,
             action, quantity, current_price, total_cost))
        
        conn.commit()
        
        # Recalculate portfolio value
        recalculate_portfolio_value(session['user_id'], competition_id)
        
        return jsonify({'success': True, 'message': f'{action.title()} order executed successfully'})
    
    except Exception as e:
        conn.rollback()
        logger.error(f"Trade execution error: {e}")
        return jsonify({'success': False, 'message': 'Trade execution failed'})
    
    finally:
        conn.close()

def recalculate_portfolio_value(student_id: int, competition_id: int):
    """Recalculate total portfolio value"""
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Sum current value of all holdings
    cursor.execute('''
        SELECT COALESCE(SUM(current_value), 0) as total_holdings_value
        FROM holdings 
        WHERE student_id = ? AND competition_id = ?
    ''', (student_id, competition_id))
    
    holdings_value = cursor.fetchone()['total_holdings_value']
    
    # Get current balance and starting balance from competitions table
    cursor.execute('''
        SELECT sp.current_balance, c.starting_balance 
        FROM student_portfolios sp
        JOIN competitions c ON sp.competition_id = c.id
        WHERE sp.student_id = ? AND sp.competition_id = ?
    ''', (student_id, competition_id))
    
    portfolio = cursor.fetchone()
    total_account_value = portfolio['current_balance'] + holdings_value
    profit_loss = total_account_value - portfolio['starting_balance']
    profit_loss_percent = (profit_loss / portfolio['starting_balance']) * 100
    
    # Update portfolio - current_value = total account value, holdings_value = just the stocks
    cursor.execute('''
        UPDATE student_portfolios 
        SET current_value = ?, holdings_value = ?, profit_loss = ?, profit_loss_percent = ?,
            last_updated = CURRENT_TIMESTAMP
        WHERE student_id = ? AND competition_id = ?
    ''', (total_account_value, holdings_value, profit_loss, profit_loss_percent, student_id, competition_id))
    
    conn.commit()
    conn.close()

@education_bp.route('/teacher/create-class', methods=['GET', 'POST'])
@login_required
@teacher_required
def create_class():
    """Create a new class"""
    if request.method == 'POST':
        try:
            logger.info(f"Create class POST request received")
            logger.info(f"Form data keys: {list(request.form.keys())}")
            logger.info(f"Form data: {dict(request.form)}")
            
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            grade_level = request.form.get('grade_level', '')
            subject = request.form.get('subject', '')
            
            logger.info(f"Parsed - name: '{name}', description: '{description}', grade_level: '{grade_level}', subject: '{subject}'")
            
            if not name:
                flash('Class name is required', 'error')
                return render_template('education/create_class.html')
            
            # Use current year and fall semester as defaults
            from datetime import datetime
            current_year = datetime.now().year
            academic_year = f"{current_year}-{current_year + 1}"
            semester = "Fall"
            
            class_id, class_code = db.create_class(
                name=name,
                teacher_id=session['user_id'],
                school_id=1,  # Default school for now
                description=description,
                academic_year=academic_year,
                semester=semester
            )
            
            if class_id:
                flash(f'Class created successfully! Class code: {class_code}', 'success')
                return redirect(url_for('education.teacher_classes'))
            else:
                flash('Failed to create class. Please try again.', 'error')
                
        except Exception as e:
            logger.error(f"Error creating class: {e}")
            flash('An error occurred while creating the class. Please try again.', 'error')
    
    return render_template('education/create_class.html')

@education_bp.route('/teacher/classes')
@teacher_required
def teacher_classes():
    """View teacher's classes"""
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT c.*, COUNT(ce.student_id) as student_count
        FROM classes c
        LEFT JOIN class_enrollments ce ON c.id = ce.class_id AND ce.is_active = 1
        WHERE c.teacher_id = ? AND c.is_active = 1
        GROUP BY c.id
        ORDER BY c.created_at DESC
    ''', (session['user_id'],))
    
    classes = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return render_template('education/teacher_classes.html', classes=classes)

@education_bp.route('/student/join-class', methods=['GET', 'POST'])
@login_required
def join_class():
    """Join a class using class code"""
    try:
        if session['role'] != 'student':
            flash('Students only', 'error')
            return redirect(url_for('education.dashboard'))
        
        if request.method == 'POST':
            logger.info(f"Student join class POST request received")
            logger.info(f"Form data: {dict(request.form)}")
            
            class_code = request.form.get('class_code', '').strip().upper()
            logger.info(f"Processing class code: '{class_code}'")
            
            if not class_code:
                flash('Please enter a class code', 'error')
                return render_template('education/join_class.html')
            
            if db.join_class(session['user_id'], class_code):
                flash('Successfully joined class!', 'success')
                return redirect(url_for('education.student_classes'))
            else:
                flash('Invalid class code or already enrolled', 'error')
        
        return render_template('education/join_class.html')
        
    except Exception as e:
        logger.error(f"Error in join_class: {e}")
        flash('An error occurred while joining the class. Please try again.', 'error')
        return render_template('education/join_class.html')

@education_bp.route('/student/classes')
@login_required
def student_classes():
    """View student's enrolled classes"""
    if session['role'] != 'student':
        return redirect(url_for('education.dashboard'))
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT c.*, u.first_name || ' ' || u.last_name as teacher_name
        FROM classes c
        JOIN class_enrollments ce ON c.id = ce.class_id
        JOIN users u ON c.teacher_id = u.id
        WHERE ce.student_id = ? AND ce.is_active = 1 AND c.is_active = 1
        ORDER BY c.name
    ''', (session['user_id'],))
    
    classes = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return render_template('education/student_classes.html', classes=classes)

@education_bp.route('/student/class/<int:class_id>/simulation')
@login_required
def student_simulation_dashboard(class_id):
    """Student view of class simulation"""
    if session['role'] != 'student':
        flash('Access denied. Students only.', 'error')
        return redirect(url_for('education.dashboard'))
    
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Verify student is enrolled in this class
        cursor.execute('''
            SELECT c.*, u.first_name || ' ' || u.last_name as teacher_name
            FROM classes c
            JOIN class_enrollments ce ON c.id = ce.class_id
            JOIN users u ON c.teacher_id = u.id
            WHERE c.id = ? AND ce.student_id = ? AND ce.is_active = 1 AND c.is_active = 1
        ''', (class_id, session['user_id']))
        
        class_info = cursor.fetchone()
        if not class_info:
            flash('Class not found or you are not enrolled', 'error')
            return redirect(url_for('education.student_classes'))
        
        class_info = dict(class_info)
        
        # Get active competition for this class
        cursor.execute('''
            SELECT * FROM competitions 
            WHERE class_id = ? AND status IN ('created', 'active')
            ORDER BY created_at DESC LIMIT 1
        ''', (class_id,))
        
        active_competition = cursor.fetchone()
        if active_competition:
            active_competition = dict(active_competition)
            
            # Get student's portfolio for this competition
            cursor.execute('''
                SELECT sp.*, u.first_name || ' ' || u.last_name as student_name
                FROM student_portfolios sp
                JOIN users u ON sp.student_id = u.id
                WHERE sp.competition_id = ? AND sp.student_id = ?
            ''', (active_competition['id'], session['user_id']))
            
            portfolio = cursor.fetchone()
            if portfolio:
                portfolio = dict(portfolio)
                
                # Get student's holdings with live price updates
                cursor.execute('''
                    SELECT * FROM holdings 
                    WHERE student_id = ? AND competition_id = ?
                    ORDER BY symbol
                ''', (session['user_id'], active_competition['id']))
                
                raw_holdings = cursor.fetchall()
                holdings = []
                
                # Get live prices for portfolio calculation
                try:
                    live_prices = get_all_live_prices()
                    if live_prices:
                        # Separate stock and crypto prices
                        stock_prices = {}
                        crypto_prices = {}
                        
                        for symbol, price in live_prices.items():
                            if isinstance(price, (int, float)) and price > 0:
                                # Check if it's a crypto (by checking if symbol is in crypto names)
                                is_crypto = any(crypto_name in symbol.lower() for crypto_name in ['bitcoin', 'ethereum', 'cardano', 'solana', 'polkadot', 'chainlink', 'litecoin', 'stellar'])
                                if is_crypto:
                                    crypto_prices[symbol] = price
                                else:
                                    stock_prices[symbol] = price
                        
                        logger.info(f"Loaded {len(stock_prices)} stock prices and {len(crypto_prices)} crypto prices")
                    else:
                        stock_prices = {}
                        crypto_prices = {}
                        logger.info("No live prices available, using buy prices")
                except Exception as e:
                    logger.error(f"Error fetching live prices: {e}")
                    stock_prices = {}
                    crypto_prices = {}
                
                total_current_value = 0
                total_profit_loss = 0
                
                for holding in raw_holdings:
                    holding_dict = dict(holding)
                    symbol = holding_dict['symbol']
                    quantity = float(holding_dict['quantity'])
                    avg_cost = float(holding_dict['average_cost'])
                    
                    # Get current price
                    current_price = None
                    
                    # Debug: Log what we're looking for
                    logger.info(f"Looking for price for symbol: {symbol}")
                    logger.info(f"Available stock symbols: {list(stock_prices.keys())[:10]}")  # Show first 10
                    
                    # Try stocks first - exact symbol match
                    if symbol in stock_prices:
                        current_price = stock_prices[symbol]
                        logger.info(f"Found stock price for {symbol}: {current_price}")
                    else:
                        # Try case-insensitive matching for stocks first
                        for stock_symbol, price in stock_prices.items():
                            if stock_symbol.upper() == symbol.upper():
                                current_price = price
                                logger.info(f"Found stock price with case match for {symbol}: {current_price}")
                                break
                        
                        # If still no price found, try crypto - look for symbol in crypto name strings
                        if not current_price:
                            for name, price in crypto_prices.items():
                                if symbol in name and isinstance(price, (int, float)) and price > 0:
                                    current_price = price
                                    logger.info(f"Found crypto price for {symbol} in {name}: {current_price}")
                                    break
                    
                    if current_price and current_price > 0:
                        current_value = quantity * current_price
                        invested_amount = quantity * avg_cost
                        profit_loss = current_value - invested_amount
                        profit_loss_percent = (profit_loss / invested_amount * 100) if invested_amount > 0 else 0
                        
                        # Update holding with live data
                        holding_dict['current_price'] = current_price
                        holding_dict['current_value'] = current_value
                        holding_dict['profit_loss'] = profit_loss
                        holding_dict['profit_loss_percent'] = profit_loss_percent
                        
                        total_current_value += current_value
                        total_profit_loss += profit_loss
                        
                        # Update the database with current prices
                        cursor.execute('''
                            UPDATE holdings 
                            SET current_price = ?, current_value = ?, 
                                profit_loss = ?, profit_loss_percent = ?, 
                                last_updated = CURRENT_TIMESTAMP
                            WHERE id = ?
                        ''', (current_price, current_value, profit_loss, profit_loss_percent, holding_dict['id']))
                        
                        logger.info(f"Updated {symbol}: price=${current_price}, value=${current_value:.2f}, P&L={profit_loss_percent:.2f}%")
                    else:
                        # No live price available - use buy price as current price (market closed)
                        logger.info(f"Using buy price as current price for {symbol} (market closed)")
                        current_price = avg_cost  # Use average cost as current price
                        current_value = quantity * current_price
                        profit_loss = 0  # No profit/loss when using buy price
                        profit_loss_percent = 0  # 0% return when using buy price
                        
                        holding_dict['current_price'] = current_price
                        holding_dict['current_value'] = current_value
                        holding_dict['profit_loss'] = profit_loss
                        holding_dict['profit_loss_percent'] = profit_loss_percent
                        
                        total_current_value += current_value
                        total_profit_loss += profit_loss
                        
                        # Update the database with buy price as current price
                        cursor.execute('''
                            UPDATE holdings 
                            SET current_price = ?, current_value = ?, 
                                profit_loss = ?, profit_loss_percent = ?, 
                                last_updated = CURRENT_TIMESTAMP
                            WHERE id = ?
                        ''', (current_price, current_value, profit_loss, profit_loss_percent, holding_dict['id']))
                        
                        logger.info(f"Updated {symbol} with buy price: price=${current_price}, value=${current_value:.2f}, P&L={profit_loss_percent:.2f}%")
                    
                    holdings.append(holding_dict)
                
                # Update portfolio totals - fix calculation for when all stocks are sold
                if len(holdings) == 0:
                    # No holdings - portfolio value should show starting balance (available to invest)
                    portfolio_total_value = active_competition['starting_balance']  # Show starting balance when no investments
                    portfolio_return_percent = 0  # No return when no investments
                    
                    logger.info(f"No holdings - portfolio value: ${active_competition['starting_balance']:.2f} (starting balance), cash balance: ${portfolio['current_balance']:.2f}")
                else:
                    # Has holdings - calculate based on invested amount
                    invested_amount = active_competition['starting_balance'] - portfolio['current_balance']
                    portfolio_total_value = portfolio['current_balance'] + total_current_value  # Cash + holdings value
                    
                    # Calculate portfolio return based on stock performance
                    portfolio_return_percent = (total_profit_loss / invested_amount * 100) if invested_amount > 0 else 0
                    
                    # Only force return to 0% when market is closed AND we're using buy prices as current prices
                    # If we have live market data, use the actual profit/loss
                    if total_profit_loss == 0 and not any(holding.get('current_price', 0) != holding.get('average_cost', 0) for holding in holdings):
                        portfolio_return_percent = 0
                        logger.info(f"Market closed - setting portfolio return to 0%")
                    else:
                        logger.info(f"Using live market data - portfolio return: {portfolio_return_percent:.2f}%")
                
                cursor.execute('''
                    UPDATE student_portfolios 
                    SET current_value = ?, holdings_value = ?, profit_loss = ?, 
                        profit_loss_percent = ?, last_updated = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (portfolio_total_value, total_current_value, total_profit_loss, 
                     portfolio_return_percent, portfolio['id']))
                
                logger.info(f"Portfolio update - Cash: ${portfolio['current_balance']:.2f}, Holdings: ${total_current_value:.2f}, Total: ${portfolio_total_value:.2f}, Return: {portfolio_return_percent:.2f}%")
                
                conn.commit()
                portfolio['holdings'] = holdings
                portfolio['current_value'] = portfolio_total_value
                portfolio['holdings_value'] = total_current_value
                
                # Debug logging
                logger.info(f"Portfolio update - Cash: ${portfolio['current_balance']:.2f}, Holdings: ${total_current_value:.2f}, Total: ${portfolio_total_value:.2f}")
                
                # Re-fetch portfolio to ensure we have the latest data
                cursor.execute('''
                    SELECT * FROM student_portfolios 
                    WHERE id = ?
                ''', (portfolio['id'],))
                updated_portfolio = cursor.fetchone()
                if updated_portfolio:
                    portfolio = dict(updated_portfolio)
                    # Preserve the holdings data that was just processed
                    portfolio['holdings'] = holdings
                
                # Get recent transactions
                cursor.execute('''
                    SELECT * FROM transactions
                    WHERE student_id = ? AND competition_id = ?
                    ORDER BY id DESC LIMIT 10
                ''', (session['user_id'], active_competition['id']))
                
                transactions = [dict(row) for row in cursor.fetchall()]
                portfolio['transactions'] = transactions
                
                # Generate portfolio growth chart data for this student
                chart_data = []
                if portfolio:
                    # Get transaction dates for timeline
                    cursor.execute('''
                        SELECT DISTINCT DATE(transaction_date) as date
                        FROM transactions 
                        WHERE student_id = ? AND competition_id = ?
                        ORDER BY transaction_date ASC
                    ''', (session['user_id'], active_competition['id']))
                    
                    transaction_dates = [dict(row)['date'] for row in cursor.fetchall()]
                    
                    # Create chart data based on current portfolio state
                    starting_balance = active_competition['starting_balance']
                    
                    if len(holdings) == 0:
                        # No holdings - show cash balance progression
                        chart_data = [
                            {
                                'date': 'Start',
                                'invested': 0,
                                'value': starting_balance
                            },
                            {
                                'date': 'Current',
                                'invested': 0,
                                'value': portfolio['current_balance']
                            }
                        ]
                    else:
                        # Has holdings - show growth from invested amount
                        invested_amount = starting_balance - portfolio['current_balance']
                        chart_data = [
                            {
                                'date': 'Start',
                                'invested': 0,
                                'value': 0
                            },
                            {
                                'date': 'Current',
                                'invested': 0,
                                'value': max(0, invested_amount)
                            }
                        ]
                    
                    # Debug logging for chart data
                    logger.info(f"Chart data generated: {len(chart_data)} points")
                    for i, point in enumerate(chart_data):
                        logger.info(f"Point {i}: {point}")
        else:
            portfolio = None
            chart_data = []
        
        conn.close()
        
        return render_template('education/student_simulation_dashboard.html', 
                             class_info=class_info,
                             active_competition=active_competition,
                             portfolio=portfolio,
                             holdings=portfolio.get('holdings', []) if portfolio else [],
                             chart_data=chart_data,
                             class_id=class_id)
                             
    except Exception as e:
        import traceback
        logger.error(f"Error in student_simulation_dashboard: {e}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        flash('Error loading simulation dashboard', 'error')
        return redirect(url_for('education.student_classes'))

@education_bp.route('/student/class/<int:class_id>/market')
@login_required
def student_market(class_id):
    """Student market view for trading"""
    if session['role'] != 'student':
        return redirect(url_for('education.dashboard'))
    
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Verify student is enrolled and get class info
        cursor.execute('''
            SELECT c.*, u.first_name || ' ' || u.last_name as teacher_name
            FROM classes c
            JOIN class_enrollments ce ON c.id = ce.class_id
            JOIN users u ON c.teacher_id = u.id
            WHERE c.id = ? AND ce.student_id = ? AND ce.is_active = 1 AND c.is_active = 1
        ''', (class_id, session['user_id']))
        
        class_info = cursor.fetchone()
        if not class_info:
            flash('Class not found or you are not enrolled', 'error')
            return redirect(url_for('education.student_classes'))
        
        class_info = dict(class_info)
        
        # Get active competition
        cursor.execute('''
            SELECT * FROM competitions 
            WHERE class_id = ? AND status = 'active'
            ORDER BY created_at DESC LIMIT 1
        ''', (class_id,))
        
        active_competition = cursor.fetchone()
        if not active_competition:
            flash('No active simulation in this class', 'error')
            return redirect(url_for('education.student_simulation_dashboard', class_id=class_id))
        
        active_competition = dict(active_competition)
        
        # Get student's portfolio
        cursor.execute('''
            SELECT * FROM student_portfolios 
            WHERE competition_id = ? AND student_id = ?
        ''', (active_competition['id'], session['user_id']))
        
        portfolio = cursor.fetchone()
        if not portfolio:
            flash('Portfolio not found', 'error')
            return redirect(url_for('education.student_simulation_dashboard', class_id=class_id))
        
        portfolio = dict(portfolio)
        
        conn.close()
        
        # Get live market prices
        from utils import get_multiple_crypto_prices
        
        # Get live crypto prices
        crypto_prices = get_multiple_crypto_prices()
        
        # Get live stock prices from the main app's comprehensive stock data
        from app import get_comprehensive_stock_data
        stock_data = get_comprehensive_stock_data()
        stock_prices = {f"{stock['name']} ({stock['symbol']})": stock['price'] for stock in stock_data}
        
        # Combine both markets for trading
        all_market_prices = {**crypto_prices, **stock_prices}
        
        # Filter out any invalid prices (0 or non-numeric)
        valid_prices = {name: price for name, price in all_market_prices.items() 
                       if isinstance(price, (int, float)) and price > 0}
        
        return render_template('education/student_market.html', 
                             class_info=class_info,
                             active_competition=active_competition,
                             portfolio=portfolio,
                             stock_prices=valid_prices)
                             
    except Exception as e:
        logger.error(f"Error in student_market: {e}")
        flash('Error loading market', 'error')
        return redirect(url_for('education.student_classes'))

@education_bp.route('/learn')
@login_required
def learning_hub():
    """Educational content hub"""
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM educational_content 
        WHERE is_published = 1
        ORDER BY difficulty_level, title
    ''', )
    
    content = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return render_template('education/learning_hub.html', content=content)

@education_bp.route('/learn/<int:content_id>')
@login_required
def view_content(content_id):
    """View educational content"""
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM educational_content WHERE id = ? AND is_published = 1
        ''', (content_id,))
        
        content = cursor.fetchone()
        if not content:
            conn.close()
            flash('Content not found', 'error')
            return redirect(url_for('education.learning_hub'))
        
        # Track progress - safely check if session values exist
        if session.get('role') == 'student' and session.get('user_id'):
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO learning_progress (student_id, content_id, progress_percent)
                    VALUES (?, ?, 100)
                ''', (session['user_id'], content_id))
                conn.commit()
            except Exception as e:
                print(f"Progress tracking error: {e}")
        
        conn.close()
        
        # Convert content to dict safely
        content_dict = {
            'id': content[0],
            'title': content[1],
            'content_type': content[2], 
            'content': content[3],
            'difficulty_level': content[4],
            'tags': content[5] or '[]',
            'is_published': content[6],
            'created_at': content[7],
            'updated_at': content[8]
        }
        
        return render_template('education/view_content.html', content=content_dict)
        
    except Exception as e:
        print(f"Error in view_content: {e}")
        flash('Sorry, there was an error loading this lesson. Please try again.', 'error')
        return redirect(url_for('education.learning_hub'))

@education_bp.route('/teacher/class/<int:class_id>/groups')
@login_required
@teacher_required
def manage_groups(class_id):
    """Manage groups within a class"""
    try:
        # Verify teacher owns this class
        conn = db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM classes WHERE id = ? AND teacher_id = ?
        ''', (class_id, session['user_id']))
        
        class_info = cursor.fetchone()
        if not class_info:
            flash('Class not found or access denied', 'error')
            return redirect(url_for('education.teacher_dashboard'))
        
        conn.close()
        
        # Get groups and ungrouped students
        groups = db.get_class_groups(class_id)
        ungrouped_students = db.get_ungrouped_students(class_id)
        
        # Add members to each group
        for group in groups:
            group['members'] = db.get_group_members(group['id'])
        
        return render_template('education/manage_groups.html', 
                             class_info=dict(class_info),
                             groups=groups,
                             ungrouped_students=ungrouped_students)
                             
    except Exception as e:
        logger.error(f"Error in manage_groups: {e}")
        flash('Error loading groups data', 'error')
        return redirect(url_for('education.teacher_dashboard'))

@education_bp.route('/teacher/class/<int:class_id>/groups/create', methods=['POST'])
@login_required
@teacher_required
def create_group(class_id):
    """Create a new group"""
    # Verify teacher owns this class
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM classes WHERE id = ? AND teacher_id = ?
    ''', (class_id, session['user_id']))
    
    class_info = cursor.fetchone()
    if not class_info:
        flash('Class not found or access denied', 'error')
        return redirect(url_for('education.teacher_dashboard'))
    
    conn.close()
    
    # Get form data
    group_name = request.form.get('group_name', '').strip()
    budget = float(request.form.get('budget', 10000.0))
    max_members = int(request.form.get('max_members', 5))
    description = request.form.get('description', '').strip()
    
    if not group_name:
        flash('Group name is required', 'error')
        return redirect(url_for('education.manage_groups', class_id=class_id))
    
    # Create the group
    group_id = db.create_group(group_name, class_id, session['user_id'], 
                              budget, max_members, description)
    
    if group_id:
        flash(f'Group "{group_name}" created successfully!', 'success')
    else:
        flash('Failed to create group', 'error')
    
    return redirect(url_for('education.manage_groups', class_id=class_id))

@education_bp.route('/teacher/class/<int:class_id>/groups/auto-assign', methods=['POST'])
@login_required
@teacher_required
def auto_assign_groups(class_id):
    """Automatically create and assign students to groups"""
    # Verify teacher owns this class
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM classes WHERE id = ? AND teacher_id = ?
    ''', (class_id, session['user_id']))
    
    class_info = cursor.fetchone()
    if not class_info:
        flash('Class not found or access denied', 'error')
        return redirect(url_for('education.teacher_dashboard'))
    
    conn.close()
    
    # Get form data
    num_groups = int(request.form.get('num_groups', 1))
    max_per_group = int(request.form.get('max_per_group', 5))
    budget_per_group = float(request.form.get('budget_per_group', 10000.0))
    
    # Get ungrouped students
    ungrouped_students = db.get_ungrouped_students(class_id)
    
    if not ungrouped_students:
        flash('No ungrouped students to assign', 'warning')
        return redirect(url_for('education.manage_groups', class_id=class_id))
    
    # Create groups and assign students
    import random
    random.shuffle(ungrouped_students)
    
    created_groups = 0
    for i in range(num_groups):
        group_name = f"Auto Group {i + 1}"
        group_id = db.create_group(group_name, class_id, session['user_id'], 
                                  budget_per_group, max_per_group, 
                                  "Auto-generated group")
        
        if group_id:
            created_groups += 1
            # Assign students to this group
            students_for_group = ungrouped_students[i::num_groups]  # Round-robin assignment
            for student in students_for_group[:max_per_group]:
                db.add_student_to_group(student['id'], group_id)
    
    flash(f'Created {created_groups} groups and assigned students randomly', 'success')
    return redirect(url_for('education.manage_groups', class_id=class_id))

@education_bp.route('/teacher/groups/<int:group_id>/add-student', methods=['POST'])
@login_required
@teacher_required
def add_student_to_group(group_id):
    """Add a student to a group"""
    student_id = request.form.get('student_id')
    
    if not student_id:
        flash('Student ID is required', 'error')
        return redirect(request.referrer or url_for('education.teacher_dashboard'))
    
    student_id = int(student_id)
    
    # Verify teacher has access to this group
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT g.class_id FROM groups g 
        WHERE g.id = ? AND g.teacher_id = ?
    ''', (group_id, session['user_id']))
    
    result = cursor.fetchone()
    if not result:
        flash('Group not found or access denied', 'error')
        return redirect(url_for('education.teacher_dashboard'))
    
    class_id = result[0]
    conn.close()
    
    # Add student to group
    if db.add_student_to_group(student_id, group_id):
        flash('Student added to group successfully', 'success')
    else:
        flash('Failed to add student to group (group may be full)', 'error')
    
    return redirect(url_for('education.manage_groups', class_id=class_id))

@education_bp.route('/teacher/groups/<int:group_id>/remove-student/<int:student_id>', methods=['POST'])
@login_required
@teacher_required
def remove_student_from_group(group_id, student_id):
    """Remove a student from a group"""
    # Verify teacher has access to this group
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT g.class_id FROM groups g 
        WHERE g.id = ? AND g.teacher_id = ?
    ''', (group_id, session['user_id']))
    
    result = cursor.fetchone()
    if not result:
        flash('Group not found or access denied', 'error')
        return redirect(url_for('education.teacher_dashboard'))
    
    class_id = result[0]
    conn.close()
    
    # Remove student from group
    if db.remove_student_from_group(student_id, group_id):
        flash('Student removed from group successfully', 'success')
    else:
        flash('Failed to remove student from group', 'error')
    
    return redirect(url_for('education.manage_groups', class_id=class_id))

# ===== ENHANCED TEACHER SIMULATION MANAGEMENT =====

@education_bp.route('/teacher/class/<int:class_id>/performance')
@login_required
@teacher_required
def class_performance_dashboard(class_id):
    """Teacher view of class performance with groups ranked by return percentage"""
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Verify teacher owns this class
        cursor.execute('''
            SELECT * FROM classes WHERE id = ? AND teacher_id = ?
        ''', (class_id, session['user_id']))
        
        class_info = cursor.fetchone()
        if not class_info:
            flash('Class not found or access denied', 'error')
            return redirect(url_for('education.teacher_classes'))
        
        class_info = dict(class_info)
        
        # Get active competition for this class
        cursor.execute('''
            SELECT * FROM competitions 
            WHERE class_id = ? AND status IN ('created', 'active')
            ORDER BY created_at DESC LIMIT 1
        ''', (class_id,))
        
        active_competition = cursor.fetchone()
        if not active_competition:
            flash('No active competition found for this class', 'error')
            return redirect(url_for('education.teacher_classes'))
        
        active_competition = dict(active_competition)
        
        # Get groups with their performance data
        cursor.execute('''
            SELECT 
                g.id,
                g.name,
                g.description,
                COUNT(gm.student_id) as member_count,
                AVG(sp.profit_loss_percent) as avg_return_percent,
                SUM(sp.current_value) as total_group_value,
                SUM(sp.current_balance) as total_group_balance
            FROM groups g
            LEFT JOIN group_members gm ON g.id = gm.group_id
            LEFT JOIN student_portfolios sp ON gm.student_id = sp.student_id AND sp.competition_id = ?
            WHERE g.class_id = ?
            GROUP BY g.id, g.name, g.description
            ORDER BY avg_return_percent DESC
        ''', (active_competition['id'], class_id))
        
        groups_performance = []
        for group in cursor.fetchall():
            group_dict = dict(group)
            group_dict['avg_return_percent'] = group_dict['avg_return_percent'] or 0
            group_dict['total_group_value'] = group_dict['total_group_value'] or 0
            group_dict['total_group_balance'] = group_dict['total_group_balance'] or 0
            groups_performance.append(group_dict)
        
        # Get individual student performance within groups
        cursor.execute('''
            SELECT 
                g.id as group_id,
                g.name as group_name,
                u.first_name,
                u.last_name,
                u.username,
                sp.current_balance,
                sp.current_value,
                sp.profit_loss_percent,
                sp.last_updated
            FROM groups g
            JOIN group_members gm ON g.id = gm.group_id
            JOIN users u ON gm.student_id = u.id
            LEFT JOIN student_portfolios sp ON gm.student_id = sp.student_id AND sp.competition_id = ?
            WHERE g.class_id = ?
            ORDER BY g.name, sp.profit_loss_percent DESC
        ''', (active_competition['id'], class_id))
        
        students_performance = cursor.fetchall()
        
        # Group students by group
        students_by_group = {}
        for student in students_performance:
            group_id = student['group_id']
            if group_id not in students_by_group:
                students_by_group[group_id] = []
            students_by_group[group_id].append(dict(student))
        
        # Get ungrouped students
        cursor.execute('''
            SELECT 
                u.first_name,
                u.last_name,
                u.username,
                sp.current_balance,
                sp.current_value,
                sp.profit_loss_percent,
                sp.last_updated
            FROM users u
            JOIN class_enrollments ce ON u.id = ce.student_id
            LEFT JOIN student_portfolios sp ON u.id = sp.student_id AND sp.competition_id = ?
            WHERE ce.class_id = ? AND ce.is_active = 1
            AND u.id NOT IN (
                SELECT gm.student_id FROM group_members gm
                JOIN groups g ON gm.group_id = g.id
                WHERE g.class_id = ?
            )
            ORDER BY sp.profit_loss_percent DESC
        ''', (active_competition['id'], class_id, class_id))
        
        ungrouped_students = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        return render_template('education/class_performance_dashboard.html',
                             class_info=class_info,
                             active_competition=active_competition,
                             groups_performance=groups_performance,
                             students_by_group=students_by_group,
                             ungrouped_students=ungrouped_students)
        
    except Exception as e:
        logger.error(f"Error in class_performance_dashboard: {e}")
        flash('Error loading performance data', 'error')
        return redirect(url_for('education.teacher_classes'))

@education_bp.route('/teacher/class/<int:class_id>/simulation')
@login_required
@teacher_required
def class_simulation_dashboard(class_id):
    """Teacher dashboard for managing class simulations"""
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Get class info
        cursor.execute('''
            SELECT c.*, u.first_name, u.last_name
            FROM classes c
            JOIN users u ON c.teacher_id = u.id
            WHERE c.id = ? AND c.teacher_id = ?
        ''', (class_id, session['user_id']))
        
        class_info = cursor.fetchone()
        if not class_info:
            flash('Class not found or you do not have permission to access it', 'error')
            return redirect(url_for('education.teacher_classes'))
        
        # Get active competition
        cursor.execute('''
            SELECT * FROM competitions 
            WHERE class_id = ? AND status IN ('planned', 'active')
            ORDER BY created_at DESC LIMIT 1
        ''', (class_id,))
        active_competition = cursor.fetchone()
        
        # Get all students in class
        cursor.execute('''
            SELECT u.id, u.first_name, u.last_name, u.username, ce.enrolled_at
            FROM class_enrollments ce
            JOIN users u ON ce.student_id = u.id
            WHERE ce.class_id = ? AND ce.is_active = 1
            ORDER BY u.first_name, u.last_name
        ''', (class_id,))
        students = cursor.fetchall()
        
        # Get groups
        cursor.execute('''
            SELECT g.*, COUNT(gm.student_id) as member_count
            FROM groups g
            LEFT JOIN group_memberships gm ON g.id = gm.group_id
            WHERE g.class_id = ?
            GROUP BY g.id
            ORDER BY g.name
        ''', (class_id,))
        groups = cursor.fetchall()
        
        # Get portfolio performance if competition is active
        portfolio_data = []
        chart_data = []
        if active_competition:
            cursor.execute('''
                SELECT 
                    u.id, u.first_name, u.last_name,
                    sp.current_balance, sp.total_invested, sp.current_value,
                    sp.holdings_value, sp.profit_loss, sp.profit_loss_percent, 
                    sp.rank_position, sp.last_updated
                FROM student_portfolios sp
                JOIN users u ON sp.student_id = u.id
                WHERE sp.competition_id = ?
                ORDER BY sp.rank_position ASC, sp.profit_loss DESC
            ''', (active_competition[0],))
            portfolio_data = cursor.fetchall()
            
            # Generate group portfolio chart data
            if portfolio_data:
                # Get transaction dates for timeline
                cursor.execute('''
                    SELECT DISTINCT DATE(transaction_date) as date
                    FROM transactions 
                    WHERE competition_id = ?
                    ORDER BY transaction_date ASC
                ''', (active_competition[0],))
                
                transaction_dates = [dict(row)['date'] for row in cursor.fetchall()]
                
                # Calculate total starting balance for the group
                total_starting_balance = active_competition[3] * len(portfolio_data)  # starting_balance * number_of_students
                
                # Build timeline points
                chart_data = [{
                    'date': 'Start',
                    'group_invested': total_starting_balance,
                    'group_value': total_starting_balance
                }]
                
                # Add intermediate points based on transaction dates
                if transaction_dates:
                    # Get current total value for the group
                    current_total_value = sum(p[6] for p in portfolio_data)  # current_value sum
                    
                    for i, date in enumerate(transaction_dates):
                        # Calculate intermediate value (simplified progression)
                        progress_ratio = (i + 1) / len(transaction_dates)
                        intermediate_value = total_starting_balance + (current_total_value - total_starting_balance) * progress_ratio
                        
                        chart_data.append({
                            'date': date,
                            'group_invested': total_starting_balance,
                            'group_value': intermediate_value
                        })
                
                # Add current point
                if portfolio_data:
                    current_total_value = sum(p[6] for p in portfolio_data)  # current_value sum
                    chart_data.append({
                        'date': 'Current',
                        'group_invested': total_starting_balance,
                        'group_value': current_total_value
                    })
        
        conn.close()
        
        return render_template('education/class_simulation_dashboard.html',
                             class_info=class_info,
                             active_competition=active_competition,
                             students=students,
                             groups=groups,
                             portfolio_data=portfolio_data,
                             chart_data=chart_data)
                             
    except Exception as e:
        logger.error(f"Error in class_simulation_dashboard: {e}")
        flash('Error loading simulation dashboard', 'error')
        return redirect(url_for('education.teacher_classes'))

# ===== STUDENT TRADING ROUTES =====

@education_bp.route('/student/trade/buy', methods=['POST'])
@login_required
def student_buy_stock():
    """Process student buy order"""
    if session['role'] != 'student':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    try:
        raw_symbol = request.form.get('symbol', '').strip()
        quantity = int(request.form.get('quantity', 0))
        portfolio_id = int(request.form.get('portfolio_id', 0))
        
        # Extract symbol from format "Company Name (SYMBOL)" if needed
        if '(' in raw_symbol and ')' in raw_symbol:
            # Extract symbol from parentheses
            symbol = raw_symbol.split('(')[1].split(')')[0].upper().strip()
        else:
            symbol = raw_symbol.upper().strip()
        
        print(f"DEBUG: Trade attempt - Raw: '{raw_symbol}', Extracted Symbol: '{symbol}', Quantity: {quantity}, Portfolio: {portfolio_id}")
        
        if not symbol or quantity <= 0 or not portfolio_id:
            return jsonify({'success': False, 'message': 'Invalid parameters'})
        
        # Get stock price from comprehensive stock data
        from app import get_comprehensive_stock_data
        stock_data = get_comprehensive_stock_data()
        print(f"DEBUG: Available symbols: {[stock['symbol'] for stock in stock_data[:5]]}")  # Show first 5
        
        current_price = None
        for stock in stock_data:
            if stock['symbol'] == symbol:
                current_price = stock['price']
                print(f"DEBUG: Found matching stock - {symbol}: ${current_price}")
                break
        
        if not current_price:
            print(f"DEBUG: Stock symbol '{symbol}' not found in stock data")
            return jsonify({'success': False, 'message': f'Stock symbol {symbol} not supported or price unavailable'})
        
        total_cost = current_price * quantity
        
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Verify portfolio belongs to student and get balance
        cursor.execute('''
            SELECT sp.*, c.status FROM student_portfolios sp
            JOIN competitions c ON sp.competition_id = c.id
            WHERE sp.id = ? AND sp.student_id = ? AND c.status = 'active'
        ''', (portfolio_id, session['user_id']))
        
        portfolio = cursor.fetchone()
        if not portfolio:
            return jsonify({'success': False, 'message': 'Portfolio not found or simulation not active'})
        
        print(f"DEBUG: Portfolio balance: {portfolio[3]}, Total cost: {total_cost}")
        if portfolio[3] < total_cost:  # current_balance < total_cost
            print(f"DEBUG: Insufficient funds - Balance: {portfolio[3]}, Cost: {total_cost}")
            return jsonify({'success': False, 'message': 'Insufficient funds'})
        else:
            print(f"DEBUG: Sufficient funds - proceeding with purchase")

        # Execute buy order
        new_balance = portfolio[3] - total_cost        # Update portfolio balance
        cursor.execute('''
            UPDATE student_portfolios 
            SET current_balance = ?, last_updated = datetime('now')
            WHERE id = ?
        ''', (new_balance, portfolio_id))
        
        # Check if holding already exists
        cursor.execute('''
            SELECT * FROM holdings WHERE student_id = ? AND competition_id = ? AND symbol = ?
        ''', (session['user_id'], portfolio[2], symbol))
        
        existing_holding = cursor.fetchone()
        
        if existing_holding:
            # Update existing holding
            # existing_holding columns: id, student_id, competition_id, symbol, asset_type, quantity, average_cost, ...
            current_quantity = existing_holding[5]  # quantity column
            current_avg_cost = existing_holding[6]  # average_cost column
            new_quantity = current_quantity + quantity
            new_avg_price = ((current_quantity * current_avg_cost) + total_cost) / new_quantity
            
            cursor.execute('''
                UPDATE holdings 
                SET quantity = ?, average_cost = ?, current_value = ? * ?
                WHERE id = ?
            ''', (new_quantity, new_avg_price, new_quantity, current_price, existing_holding[0]))
        else:
            # Create new holding
            cursor.execute('''
                INSERT INTO holdings (student_id, competition_id, symbol, asset_type, quantity, average_cost, current_value)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (session['user_id'], portfolio[2], symbol, 'stock', quantity, current_price, total_cost))
        
        # Record transaction
        cursor.execute('''
            INSERT INTO transactions (student_id, competition_id, symbol, asset_type, transaction_type, quantity, price_per_unit, total_amount)
            VALUES (?, ?, ?, ?, 'buy', ?, ?, ?)
        ''', (session['user_id'], portfolio[2], symbol, 'stock', quantity, current_price, total_cost))
        
        conn.commit()
        conn.close()
        
        # Recalculate portfolio value after trade
        recalculate_portfolio_value(session['user_id'], portfolio[2])
        
        response_data = {
            'success': True, 
            'message': f'Successfully bought {quantity} shares of {symbol} for ${total_cost:.2f}',
            'new_balance': new_balance
        }
        print(f"DEBUG: Sending response: {response_data}")
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error in student_buy_stock: {e}")
        return jsonify({'success': False, 'message': 'Error processing buy order'})

@education_bp.route('/api/portfolio-data/<int:competition_id>')
@login_required
def get_portfolio_data(competition_id):
    """API endpoint to get real-time portfolio data for charts"""
    if session['role'] != 'student':
        return jsonify({'success': False, 'message': 'Students only'})
    
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Get portfolio
        cursor.execute('''
            SELECT * FROM student_portfolios 
            WHERE student_id = ? AND competition_id = ?
        ''', (session['user_id'], competition_id))
        
        portfolio = cursor.fetchone()
        if not portfolio:
            return jsonify({'success': False, 'message': 'Portfolio not found'})
        
        portfolio = dict(portfolio)
        
        # Get historical transactions for chart data
        cursor.execute('''
            SELECT transaction_date, transaction_type, total_amount, symbol, quantity, price_per_unit
            FROM transactions 
            WHERE student_id = ? AND competition_id = ?
            ORDER BY transaction_date ASC
        ''', (session['user_id'], competition_id))
        
        transactions = [dict(row) for row in cursor.fetchall()]
        
        # Get competition info
        cursor.execute('SELECT starting_balance, start_date FROM competitions WHERE id = ?', (competition_id,))
        competition = dict(cursor.fetchone())
        
        # Get current holdings for real-time calculation
        cursor.execute('''
            SELECT symbol, quantity, average_cost, current_price, current_value
            FROM holdings 
            WHERE student_id = ? AND competition_id = ?
        ''', (session['user_id'], competition_id))
        
        current_holdings = [dict(row) for row in cursor.fetchall()]
        
        # Close database connection before external API calls
        conn.close()
        
        # Get current market prices for real-time portfolio calculation
        from app import get_stock_prices
        current_prices = get_stock_prices()
        
        # Build simple timeline from transactions
        portfolio_timeline = []
        running_balance = competition['starting_balance']
        holdings = {}
        
        # Add starting point
        portfolio_timeline.append({
            'date': competition['start_date'],
            'value': running_balance
        })
        
        # Process each transaction to build timeline
        for txn in transactions:
            symbol = txn['symbol']
            quantity = txn['quantity']
            
            if txn['transaction_type'] == 'buy':
                running_balance -= txn['total_amount']
                if symbol not in holdings:
                    holdings[symbol] = {'quantity': 0, 'avg_cost': 0}
                
                # Calculate new average cost
                old_quantity = holdings[symbol]['quantity']
                old_total_cost = old_quantity * holdings[symbol]['avg_cost']
                new_total_cost = old_total_cost + txn['total_amount']
                new_quantity = old_quantity + quantity
                
                holdings[symbol]['quantity'] = new_quantity
                holdings[symbol]['avg_cost'] = new_total_cost / new_quantity if new_quantity > 0 else 0
                
            else:  # sell
                running_balance += txn['total_amount']
                if symbol in holdings:
                    holdings[symbol]['quantity'] -= quantity
                    if holdings[symbol]['quantity'] <= 0:
                        del holdings[symbol]
            
            # Calculate portfolio value at this transaction point using current market prices
            holdings_value = 0
            for holding_symbol, holding_data in holdings.items():
                # Try to get current market price
                current_market_price = None
                
                # Check if it's a stock we have data for
                from app import get_comprehensive_stock_data
                stock_data = get_comprehensive_stock_data()
                # Convert list to dict for easy lookup
                stock_dict = {stock['symbol']: stock for stock in stock_data}
                if holding_symbol in stock_dict:
                    current_market_price = stock_dict[holding_symbol]['price']
                
                # Use current market price if available, otherwise use average cost
                price_to_use = current_market_price if current_market_price else holding_data['avg_cost']
                holdings_value += holding_data['quantity'] * price_to_use
            
            total_value = running_balance + holdings_value
            
            portfolio_timeline.append({
                'date': txn['transaction_date'],
                'value': total_value
            })
        
        return jsonify({
            'success': True,
            'portfolio': {
                'current_balance': portfolio['current_balance'],
                'current_value': portfolio['current_value'],
                'profit_loss': portfolio['profit_loss'],
                'profit_loss_percent': portfolio['profit_loss_percent']
            },
            'timeline': portfolio_timeline
        })
        
    except Exception as e:
        logger.error(f"Error fetching portfolio data: {e}")
        return jsonify({'success': False, 'message': 'Error fetching portfolio data'})

@education_bp.route('/api/market-prices')
@login_required
def get_market_prices():
    """API endpoint to get live market prices for student trading"""
    try:
        # Get live crypto prices
        from utils import get_multiple_crypto_prices
        crypto_prices = get_multiple_crypto_prices()
        
        # Get live stock prices
        from app import get_comprehensive_stock_data
        stock_data = get_comprehensive_stock_data()
        stock_prices = {f"{stock['name']} ({stock['symbol']})" if stock['name'] else stock['symbol']: stock['price'] for stock in stock_data}
        
        # Combine both markets
        all_prices = {**crypto_prices, **stock_prices}
        
        # Filter out invalid prices
        valid_prices = {name: price for name, price in all_prices.items() 
                       if isinstance(price, (int, float)) and price > 0}
        
        return jsonify({
            'success': True,
            'prices': valid_prices,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error fetching market prices: {e}")
        return jsonify({
            'success': False,
            'message': 'Error fetching market prices',
            'prices': {}
        })

@education_bp.route('/api/live-prices')
@login_required
def get_live_prices():
    """Get real-time live market prices"""
    try:
        # Get live prices from the updater
        live_prices = get_all_live_prices()
        
        if not live_prices:
            # Fallback to cached prices if no live data
            from utils import get_multiple_crypto_prices
            from app import get_comprehensive_stock_data
            crypto_prices = get_multiple_crypto_prices()
            stock_data = get_comprehensive_stock_data()
            stock_prices = {stock['symbol']: stock['price'] for stock in stock_data}
            live_prices = {**crypto_prices, **stock_prices}
        
        return jsonify({
            'success': True,
            'prices': live_prices,
            'timestamp': datetime.now().isoformat(),
            'live': len(live_prices) > 0
        })
        
    except Exception as e:
        logger.error(f"Error getting live prices: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@education_bp.route('/student/trade/sell', methods=['POST'])
@login_required
def student_sell_stock():
    """Process student sell order"""
    if session['role'] != 'student':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    try:
        raw_symbol = request.form.get('symbol', '').strip()
        quantity = int(request.form.get('quantity', 0))
        portfolio_id = int(request.form.get('portfolio_id', 0))
        
        # Extract symbol from format "Company Name (SYMBOL)" if needed
        if '(' in raw_symbol and ')' in raw_symbol:
            # Extract symbol from parentheses
            symbol = raw_symbol.split('(')[1].split(')')[0].upper().strip()
        else:
            symbol = raw_symbol.upper().strip()
        
        if not symbol or quantity <= 0 or not portfolio_id:
            return jsonify({'success': False, 'message': 'Invalid parameters'})
        
        # Get stock price from comprehensive stock data
        from app import get_comprehensive_stock_data
        stock_data = get_comprehensive_stock_data()
        
        current_price = None
        for stock in stock_data:
            if stock['symbol'] == symbol:
                current_price = stock['price']
                break
        
        if not current_price:
            return jsonify({'success': False, 'message': f'Stock symbol {symbol} not supported or price unavailable'})
        
        if not current_price or current_price <= 0:
            return jsonify({'success': False, 'message': f'Price not available for {symbol}'})
        
        total_proceeds = current_price * quantity
        
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Verify portfolio and get holding
        cursor.execute('''
            SELECT sp.*, c.status FROM student_portfolios sp
            JOIN competitions c ON sp.competition_id = c.id
            WHERE sp.id = ? AND sp.student_id = ? AND c.status = 'active'
        ''', (portfolio_id, session['user_id']))
        
        portfolio = cursor.fetchone()
        if not portfolio:
            return jsonify({'success': False, 'message': 'Portfolio not found or simulation not active'})
        
        # Check holding
        cursor.execute('''
            SELECT * FROM holdings WHERE student_id = ? AND competition_id = ? AND symbol = ?
        ''', (session['user_id'], portfolio[2], symbol))
        
        holding = cursor.fetchone()
        if not holding or holding[5] < quantity:  # quantity is column 5
            return jsonify({'success': False, 'message': 'Insufficient shares to sell'})
        
        # Execute sell order
        new_balance = portfolio[3] + total_proceeds  # current_balance is column 3
        new_quantity = holding[5] - quantity  # quantity is column 5
        
        # Update portfolio balance
        cursor.execute('''
            UPDATE student_portfolios 
            SET current_balance = ?, last_updated = datetime('now')
            WHERE id = ?
        ''', (new_balance, portfolio[0]))  # portfolio id is column 0
        
        if new_quantity > 0:
            # Update holding
            cursor.execute('''
                UPDATE holdings 
                SET quantity = ?, current_value = ? * ?, current_price = ?, last_updated = datetime('now')
                WHERE id = ?
            ''', (new_quantity, new_quantity, current_price, current_price, holding[0]))
        else:
            # Delete holding if no shares left
            cursor.execute('DELETE FROM holdings WHERE id = ?', (holding[0],))
        
        # Record transaction
        cursor.execute('''
            INSERT INTO transactions (student_id, competition_id, symbol, asset_type, transaction_type, quantity, price_per_unit, total_amount)
            VALUES (?, ?, ?, 'stock', 'sell', ?, ?, ?)
        ''', (session['user_id'], portfolio[2], symbol, quantity, current_price, total_proceeds))
        
        conn.commit()
        conn.close()
        
        # Recalculate portfolio value after trade
        recalculate_portfolio_value(session['user_id'], portfolio[2])
        
        response_data = {
            'success': True, 
            'message': f'Successfully sold {quantity} shares of {symbol} for ${total_proceeds:.2f}',
            'new_balance': new_balance
        }
        print(f"DEBUG: Sending sell response: {response_data}")
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error in student_sell_stock: {e}")
        return jsonify({'success': False, 'message': 'Error processing sell order'})
                             
    except Exception as e:
        logger.error(f"Error in class_simulation_dashboard: {e}")
        flash('Error loading simulation dashboard', 'error')
        return redirect(url_for('education.teacher_classes'))

@education_bp.route('/teacher/class/<int:class_id>/create-simulation', methods=['GET', 'POST'])
@login_required
@teacher_required
def create_simulation(class_id):
    """Create a new trading simulation for the class"""
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            duration_days = int(request.form.get('duration_days', 30))
            starting_balance = float(request.form.get('starting_balance', 10000.00))
            
            if not name:
                flash('Simulation name is required', 'error')
                return redirect(request.url)
            
            # Create the competition
            from datetime import datetime, timedelta
            start_date = datetime.now()
            end_date = start_date + timedelta(days=duration_days)
            
            competition_id = db.create_competition(
                name=name,
                description=description, 
                class_id=class_id,
                start_date=start_date,
                end_date=end_date,
                starting_balance=starting_balance,
                created_by=session['user_id']
            )
            
            if competition_id:
                flash(f'Simulation "{name}" created successfully!', 'success')
                return redirect(url_for('education.class_simulation_dashboard', class_id=class_id))
            else:
                flash('Failed to create simulation', 'error')
                
        except Exception as e:
            logger.error(f"Error creating simulation: {e}")
            flash('Error creating simulation', 'error')
    
    return render_template('education/create_simulation.html', class_id=class_id)

@education_bp.route('/teacher/simulation/<int:competition_id>/start', methods=['POST'])
@login_required
@teacher_required
def start_simulation(competition_id):
    """Start the trading simulation"""
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Verify teacher owns this competition
        cursor.execute('''
            SELECT c.id, c.class_id, cl.teacher_id
            FROM competitions c
            JOIN classes cl ON c.class_id = cl.id
            WHERE c.id = ? AND cl.teacher_id = ?
        ''', (competition_id, session['user_id']))
        
        competition = cursor.fetchone()
        if not competition:
            flash('Competition not found or no permission', 'error')
            return redirect(url_for('education.teacher_classes'))
        
        # Update competition status to active
        cursor.execute('''
            UPDATE competitions 
            SET status = 'active', start_date = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (competition_id,))
        
        conn.commit()
        conn.close()
        
        flash('Simulation started! Students can now begin trading.', 'success')
        return redirect(url_for('education.class_simulation_dashboard', class_id=competition[1]))
        
    except Exception as e:
        logger.error(f"Error starting simulation: {e}")
        flash('Error starting simulation', 'error')
        return redirect(url_for('education.teacher_classes'))

@education_bp.route('/teacher/simulation/<int:competition_id>/pause', methods=['POST'])
@login_required
@teacher_required
def pause_simulation(competition_id):
    """Pause the trading simulation"""
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Verify teacher owns this competition
        cursor.execute('''
            SELECT c.id, c.class_id, cl.teacher_id
            FROM competitions c
            JOIN classes cl ON c.class_id = cl.id
            WHERE c.id = ? AND cl.teacher_id = ?
        ''', (competition_id, session['user_id']))
        
        competition = cursor.fetchone()
        if not competition:
            flash('Competition not found or no permission', 'error')
            return redirect(url_for('education.teacher_classes'))
        
        # Update competition status to planned (paused)
        cursor.execute('''
            UPDATE competitions 
            SET status = 'planned'
            WHERE id = ?
        ''', (competition_id,))
        
        conn.commit()
        conn.close()
        
        flash('Simulation paused. Trading is temporarily disabled.', 'warning')
        return redirect(url_for('education.class_simulation_dashboard', class_id=competition[1]))
        
    except Exception as e:
        logger.error(f"Error pausing simulation: {e}")
        flash('Error pausing simulation', 'error')
        return redirect(url_for('education.teacher_classes'))

@education_bp.route('/teacher/simulation/<int:competition_id>/end', methods=['POST'])
@login_required
@teacher_required
def end_simulation(competition_id):
    """End the trading simulation"""
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Verify teacher owns this competition
        cursor.execute('''
            SELECT c.id, c.class_id, cl.teacher_id
            FROM competitions c
            JOIN classes cl ON c.class_id = cl.id
            WHERE c.id = ? AND cl.teacher_id = ?
        ''', (competition_id, session['user_id']))
        
        competition = cursor.fetchone()
        if not competition:
            flash('Competition not found or no permission', 'error')
            return redirect(url_for('education.teacher_classes'))
        
        # Update competition status to completed
        cursor.execute('''
            UPDATE competitions 
            SET status = 'completed', end_date = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (competition_id,))
        
        conn.commit()
        conn.close()
        
        flash('Simulation completed! Final results are now available.', 'success')
        return redirect(url_for('education.class_simulation_dashboard', class_id=competition[1]))
        
    except Exception as e:
        logger.error(f"Error ending simulation: {e}")
        flash('Error ending simulation', 'error')
        return redirect(url_for('education.teacher_classes'))

@education_bp.route('/debug/simulation/<int:class_id>')
@login_required
def debug_simulation(class_id):
    """Debug route to check simulation access"""
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        # Check if student is enrolled
        cursor.execute('''
            SELECT c.*, ce.is_active as enrollment_active
            FROM classes c
            JOIN class_enrollments ce ON c.id = ce.class_id
            WHERE c.id = ? AND ce.student_id = ?
        ''', (class_id, session['user_id']))
        
        class_info = cursor.fetchone()
        if class_info:
            class_info = dict(class_info)
            return jsonify({
                'success': True,
                'class_info': class_info,
                'user_id': session['user_id'],
                'user_role': session['role']
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Not enrolled in this class',
                'user_id': session['user_id'],
                'user_role': session['role']
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })
    finally:
        conn.close()

@education_bp.route('/performance')
def performance():
    """Show student portfolio performance and profit/loss"""
    print(f"DEBUG: Session keys: {list(session.keys())}")
    print(f"DEBUG: Session role: {session.get('role', 'NOT_SET')}")
    if 'role' not in session or session['role'] != 'student':
        print(f"DEBUG: Redirecting to login - role: {session.get('role', 'NOT_SET')}")
        return redirect(url_for('education.login'))
    
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        user_id = session['user_id']
        
        # Get student's portfolio data across all competitions
        cursor.execute('''
            SELECT c.id, c.name, c.starting_balance, sp.current_value, 
                   sp.current_balance, sp.holdings_value, sp.profit_loss_percent,
                   c.start_date, c.status
            FROM competitions c
            JOIN student_portfolios sp ON c.id = sp.competition_id
            WHERE sp.student_id = ?
            ORDER BY c.start_date DESC
        ''', (user_id,))
        
        portfolios = [dict(row) for row in cursor.fetchall()]
        
        # Calculate overall metrics
        total_invested = sum(p['starting_balance'] for p in portfolios)
        total_current_value = sum(p['current_value'] for p in portfolios)
        total_profit_loss = total_current_value - total_invested
        overall_return_pct = (total_profit_loss / total_invested * 100) if total_invested > 0 else 0
        
        # Use profit_loss_percent from database if available, otherwise calculate
        for portfolio in portfolios:
            if portfolio.get('profit_loss_percent') is not None:
                portfolio['total_return_percentage'] = portfolio['profit_loss_percent']
            else:
                portfolio['total_return_percentage'] = ((portfolio['current_value'] - portfolio['starting_balance']) / portfolio['starting_balance'] * 100) if portfolio['starting_balance'] > 0 else 0
        
        # Get portfolio value over time for chart - simplified version for now
        chart_data = []
        
        if portfolios:
            # Create a simple timeline showing progression
            chart_data = [
                {
                    'date': 'Start',
                    'invested': total_invested,
                    'value': total_invested
                },
                {
                    'date': 'Current',
                    'invested': total_invested,
                    'value': total_current_value
                }
            ]
            
            # If there are transactions, add some intermediate points
            cursor.execute('''
                SELECT DISTINCT DATE(transaction_date) as date
                FROM transactions 
                WHERE student_id = ?
                ORDER BY transaction_date ASC
            ''', (user_id,))
            
            transaction_dates = [dict(row)['date'] for row in cursor.fetchall()]
            
            # Add intermediate points if we have transactions
            if transaction_dates:
                for i, date in enumerate(transaction_dates):
                    # Calculate intermediate value (simplified)
                    progress_ratio = (i + 1) / len(transaction_dates)
                    intermediate_value = total_invested + (total_current_value - total_invested) * progress_ratio
                    
                    chart_data.insert(-1, {
                        'date': date,
                        'invested': total_invested,
                        'value': intermediate_value
                    })
        
        conn.close()
        
        return render_template('education/simple_performance.html',
                             portfolios=portfolios,
                             total_invested=total_invested,
                             total_current_value=total_current_value,
                             total_profit_loss=total_profit_loss,
                             overall_return_pct=overall_return_pct,
                             chart_data=chart_data)
        
    except Exception as e:
        logger.error(f"Error in performance route: {e}")
        flash('Error loading performance data', 'error')
        return redirect(url_for('education.dashboard'))
