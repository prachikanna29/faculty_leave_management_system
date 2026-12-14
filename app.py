from flask import (Flask,render_template, request,redirect,url_for,session,flash,send_from_directory)

from flask_mysqldb import MySQL
from config import Config

import os
import time
from datetime import datetime

from datetime import datetime, timedelta
from werkzeug.utils import secure_filename



# =====================================================
# FLASK APPLICATION
# =====================================================

app = Flask(__name__)

app.config.from_object(Config)

import os
from werkzeug.utils import secure_filename

os.makedirs(app.config['UPLOAD_FOLDER'],exist_ok =True)

# app.secret_key = 'faculty_leave_management_2026'


# =====================================================
# UPLOAD FOLDER
# =====================================================

# Files will be stored inside:
# static/uploads/

UPLOAD_FOLDER = os.path.join(
    app.root_path,
    'static',
    'uploads'
)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Create folder automatically if it doesn't exist

os.makedirs(
    app.config['UPLOAD_FOLDER'],
    exist_ok=True
)


# =====================================================
# ALLOWED FILE EXTENSIONS
# =====================================================

ALLOWED_EXTENSIONS = {
    'pdf',
    'jpg',
    'jpeg',
    'png',
    'doc',
    'docx'
}


def allowed_file(filename):

    return (
        '.' in filename
        and
        filename.rsplit('.', 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# =====================================================
# MYSQL
# =====================================================

mysql = MySQL(app)



# =====================================================
# HOME PAGE
# =====================================================

@app.route('/')
def home():

    return render_template(
        'login.html'
    )


# =====================================================
# LOGIN
# =====================================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        role = request.form['role']
        email = request.form['email']
        password = request.form['password']

        cursor = mysql.connection.cursor()


        # =================================================
        # ADMIN LOGIN
        # =================================================

        if role == 'admin':

            cursor.execute("""
                SELECT *
                FROM admin
                WHERE email=%s
                AND password=%s
            """, (
                email,
                password
            ))

            admin = cursor.fetchone()

            cursor.close()

            if admin:

                session['admin_id'] = admin[0]
                session['admin_name'] = admin[1]

                return redirect(
                    url_for('admin_dashboard')
                )

            else:

                flash(
                    'Invalid Admin Email or Password',
                    'danger'
                )

                return redirect(
                    url_for('home')
                )


        # =================================================
        # PERMANENT TEACHER LOGIN
        # =================================================

        elif role == 'permanent':

            cursor.execute("""
                SELECT *
                FROM teacher
                WHERE email=%s
                AND password=%s
                AND staff_type=%s
            """, (
                email,
                password,
                'Permanent'
            ))

            teacher = cursor.fetchone()

            cursor.close()

            if teacher:

                session['teacher_id'] = teacher[0]
                session['teacher_name'] = teacher[1]
                session['staff_type'] = 'Permanent'

                return redirect(
                    url_for('teacher_dashboard')
                )

            else:

                flash(
                    'Invalid Permanent Teacher Email or Password',
                    'danger'
                )

                return redirect(
                    url_for('home')
                )


        # =================================================
        # CONSOLIDATED TEACHER LOGIN
        # =================================================

        elif role == 'consolidated':

            cursor.execute("""
                SELECT *
                FROM teacher
                WHERE email=%s
                AND password=%s
                AND staff_type=%s
            """, (
                email,
                password,
                'Consolidated'
            ))

            teacher = cursor.fetchone()

            cursor.close()

            if teacher:

                session['teacher_id'] = teacher[0]
                session['teacher_name'] = teacher[1]
                session['staff_type'] = 'Consolidated'

                return redirect(
                    url_for('teacher_dashboard')
                )

            else:

                flash(
                    'Invalid Consolidated Teacher Email or Password',
                    'danger'
                )

                return redirect(
                    url_for('home')
                )


    return render_template(
        'login.html'
    )


# =====================================================
# TEACHER DASHBOARD
# =====================================================

@app.route('/teacher_dashboard')
def teacher_dashboard():

    if 'teacher_id' not in session:
        return redirect(url_for('home'))

    teacher_id = session['teacher_id']

    cursor = mysql.connection.cursor()

    # =================================================
    # GET TEACHER INFORMATION + LEAVE LIMITS
    # =================================================

    cursor.execute("""
        SELECT
            id,
            name,
            email,
            phone,
            password,
            department,
            staff_type,
            leave_year,
            casual_leave_limit,
            medical_leave_limit,
            duty_leave_unlimited
        FROM teacher
        WHERE id=%s
    """, (teacher_id,))

    teacher = cursor.fetchone()

    if not teacher:
        cursor.close()
        return redirect(url_for('logout'))

    # =================================================
    # GET LEAVE LIMITS FROM DATABASE
    # =================================================

    casual_total = teacher[8] if teacher[8] is not None else 0
    medical_total = teacher[9] if teacher[9] is not None else 0

    # Duty leave is unlimited
    duty_leave_unlimited = teacher[10]

    # =================================================
    # CASUAL LEAVE USED
    # =================================================

    cursor.execute("""
        SELECT COALESCE(SUM(days), 0)
        FROM leave_application
        WHERE teacher_id=%s
        AND leave_type='Casual'
        AND status='Approved'
    """, (teacher_id,))

    casual_used = cursor.fetchone()[0] or 0

    casual_remaining = max(
        casual_total - casual_used,
        0
    )

    # =================================================
    # MEDICAL LEAVE USED
    # =================================================

    cursor.execute("""
        SELECT COALESCE(SUM(days), 0)
        FROM leave_application
        WHERE teacher_id=%s
        AND leave_type='Medical'
        AND status='Approved'
    """, (teacher_id,))

    medical_used = cursor.fetchone()[0] or 0

    medical_remaining = max(
        medical_total - medical_used,
        0
    )

    # =================================================
    # RECENT LEAVE APPLICATIONS
    # =================================================

    cursor.execute("""
        SELECT *
        FROM leave_application
        WHERE teacher_id=%s
        ORDER BY leave_id DESC
        LIMIT 5
    """, (teacher_id,))

    leaves = cursor.fetchall()

    # =================================================
    # UNREAD APPROVED LEAVES
    # =================================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM leave_application
        WHERE teacher_id=%s
        AND status='Approved'
        AND is_read=0
    """, (teacher_id,))

    approved_unread = cursor.fetchone()[0]

    # =================================================
    # UNREAD REJECTED LEAVES
    # =================================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM leave_application
        WHERE teacher_id=%s
        AND status='Rejected'
        AND is_read=0
    """, (teacher_id,))

    rejected_unread = cursor.fetchone()[0]

    cursor.close()

    # =================================================
    # SHOW DASHBOARD
    # =================================================

    return render_template(
        'teacher_dashboard.html',

        teacher=teacher,

        leaves=leaves,

        casual_total=casual_total,
        casual_remaining=casual_remaining,

        medical_total=medical_total,
        medical_remaining=medical_remaining,

        duty_leave_unlimited=duty_leave_unlimited,

        approved_unread=approved_unread,
        rejected_unread=rejected_unread
    )

# =====================================================
# APPLY LEAVE PAGE
# =====================================================

@app.route('/apply_leave')
def apply_leave():

    if 'teacher_id' not in session:
        return redirect(url_for('home'))

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT
            name,
            email,
            department,
            staff_type
        FROM teacher
        WHERE id=%s
    """, (
        session['teacher_id'],
    ))

    teacher = cursor.fetchone()

    # Get college holidays
    cursor.execute("""
        SELECT holiday_date
        FROM leave_holidays
        ORDER BY holiday_date
    """)

    holiday_rows = cursor.fetchall()

    cursor.close()

    holidays = []

    for row in holiday_rows:

        if row[0]:
            holidays.append(row[0].strftime('%Y-%m-%d'))

    return render_template(
        'apply_leave.html',
        teacher=teacher,
        holidays=holidays
    )

# =====================================================
# LEAVE HISTORY
# =====================================================

@app.route('/leave_history')
def leave_history():

    if 'teacher_id' not in session:
        return redirect(url_for('home'))

    teacher_id = session['teacher_id']

    # =================================================
    # FILTER VALUES
    # =================================================

    search = request.args.get('search', '').strip()
    leave_type = request.args.get('leave_type', '').strip()
    status = request.args.get('status', '').strip()
    year = request.args.get('year', '').strip()

    cursor = mysql.connection.cursor()

    # =================================================
    # BASE QUERY
    # =================================================

    query = """
        SELECT *
        FROM leave_application
        WHERE teacher_id=%s
    """

    params = [teacher_id]

    # =================================================
    # SEARCH
    # =================================================

    if search:

        query += """
            AND (
                reason LIKE %s
                OR adjustment LIKE %s
                OR leave_type LIKE %s
            )
        """

        search_value = '%' + search + '%'

        params.extend([
            search_value,
            search_value,
            search_value
        ])

    # =================================================
    # LEAVE TYPE FILTER
    # =================================================

    if leave_type in ['Casual', 'Medical', 'Duty']:

        query += """
            AND leave_type=%s
        """

        params.append(leave_type)

    # =================================================
    # STATUS FILTER
    # =================================================

    if status in [
        'Pending',
        'Approved',
        'Rejected',
        'Returned'
    ]:

        query += """
            AND status=%s
        """

        params.append(status)

    # =================================================
    # YEAR FILTER
    # =================================================

    if year.isdigit():

        query += """
            AND YEAR(from_date)=%s
        """

        params.append(int(year))

    # =================================================
    # ORDER
    # =================================================

    query += """
        ORDER BY from_date DESC
    """

    cursor.execute(
        query,
        tuple(params)
    )

    all_leaves = cursor.fetchall()

    # =================================================
    # GROUP BY YEAR
    # =================================================

    yearly_leaves = {}

    for leave in all_leaves:

        if leave[3]:

            leave_year = leave[3].year

            if leave_year not in yearly_leaves:

                yearly_leaves[leave_year] = []

            yearly_leaves[leave_year].append(leave)

    # =================================================
    # YEARLY APPROVED TOTAL
    # =================================================

    yearly_totals = {}

    for leave_year, year_leaves in yearly_leaves.items():

        total = 0

        for leave in year_leaves:

            # leave[7] = status
            # leave[5] = days

            if leave[7] == 'Approved':

                total += leave[5]

        yearly_totals[leave_year] = total

    # =================================================
    # GET AVAILABLE YEARS
    # =================================================

    cursor.execute("""
        SELECT DISTINCT YEAR(from_date)
        FROM leave_application
        WHERE teacher_id=%s
        AND from_date IS NOT NULL
        ORDER BY YEAR(from_date) DESC
    """, (
        teacher_id,
    ))

    years = cursor.fetchall()

    years = [
        row[0]
        for row in years
        if row[0]
    ]

    # =================================================
    # MARK APPROVED / REJECTED AS READ
    # =================================================

    cursor.execute("""
        UPDATE leave_application
        SET is_read=1
        WHERE teacher_id=%s
        AND status IN ('Approved', 'Rejected')
    """, (
        teacher_id,
    ))

    mysql.connection.commit()

    cursor.close()

    # =================================================
    # SHOW PAGE
    # =================================================

    return render_template(

        'leave_history.html',

        teacher_name=session['teacher_name'],

        yearly_leaves=yearly_leaves,

        yearly_totals=yearly_totals,

        years=years,

        search=search,

        selected_leave_type=leave_type,

        selected_status=status,

        selected_year=year
    )


# =====================================================
# APPROVED LEAVES
# =====================================================

@app.route('/approved_leaves')
def approved_leaves():

    if 'teacher_id' not in session:

        return redirect(
            url_for('home')
        )

    teacher_id = session['teacher_id']

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT *
        FROM leave_application
        WHERE teacher_id=%s
        AND status='Approved'
        ORDER BY from_date DESC
    """, (
        teacher_id,
    ))

    leaves = cursor.fetchall()


    # Mark as read

    cursor.execute("""
        UPDATE leave_application
        SET is_read=1
        WHERE teacher_id=%s
        AND status='Approved'
    """, (
        teacher_id,
    ))

    mysql.connection.commit()

    cursor.close()

    return render_template(

        'approved_leaves.html',

        teacher_name=session['teacher_name'],

        leaves=leaves
    )


# =====================================================
# REJECTED LEAVES
# =====================================================

@app.route('/rejected_leaves')
def rejected_leaves():

    if 'teacher_id' not in session:

        return redirect(
            url_for('home')
        )

    teacher_id = session['teacher_id']

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT *
        FROM leave_application
        WHERE teacher_id=%s
        AND status='Rejected'
        ORDER BY from_date DESC
    """, (
        teacher_id,
    ))

    leaves = cursor.fetchall()


    # Mark as read

    cursor.execute("""
        UPDATE leave_application
        SET is_read=1
        WHERE teacher_id=%s
        AND status='Rejected'
    """, (
        teacher_id,
    ))

    mysql.connection.commit()

    cursor.close()

    return render_template(

        'rejected_leaves.html',

        teacher_name=session['teacher_name'],

        leaves=leaves
    )


# =====================================================
# CALCULATE ACTUAL LEAVE DAYS
# EXCLUDES SUNDAYS AND COLLEGE HOLIDAYS
# =====================================================

def calculate_leave_days(from_date, to_date):

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT holiday_date
        FROM leave_holidays
        WHERE holiday_date BETWEEN %s AND %s
    """, (
        from_date,
        to_date
    ))

    holiday_rows = cursor.fetchall()

    cursor.close()

    # Store holidays in a set
    holidays = set()

    for row in holiday_rows:
        holidays.add(row[0])

    total_days = 0

    current_date = from_date

    while current_date <= to_date:

        # Sunday
        if current_date.weekday() == 6:
            current_date += timedelta(days=1)
            continue

        # College holiday
        if current_date in holidays:
            current_date += timedelta(days=1)
            continue

        # Working day
        total_days += 1

        current_date += timedelta(days=1)

    return total_days


# =====================================================
# SUBMIT NEW LEAVE APPLICATION
# =====================================================

@app.route('/submit_leave', methods=['POST'])
def submit_leave():

    if 'teacher_id' not in session:
        return redirect(url_for('home'))

    teacher_id = session['teacher_id']


    # =================================================
    # FORM DATA
    # =================================================

    leave_type = request.form.get(
        'leave_type',
        ''
    ).strip()

    from_date = request.form.get(
        'from_date',
        ''
    )

    to_date = request.form.get(
        'to_date',
        ''
    )

    reason = request.form.get(
        'reason',
        ''
    ).strip()

    adjustment = request.form.get(
        'adjustment',
        ''
    ).strip()


    # =================================================
    # ALLOWED LEAVE TYPES
    # =================================================

    allowed_leave_types = [
        'Casual',
        'Medical',
        'Duty'
    ]

    if leave_type not in allowed_leave_types:

        flash(
            'Invalid leave type selected.',
            'danger'
        )

        return redirect(
            url_for('apply_leave')
        )


    # =================================================
    # BASIC VALIDATION
    # =================================================

    if not from_date or not to_date or not reason:

        flash(
            'Please fill all required fields.',
            'danger'
        )

        return redirect(
            url_for('apply_leave')
        )


    # =================================================
    # CONVERT DATES
    # =================================================

    try:

        start_date = datetime.strptime(
            from_date,
            '%Y-%m-%d'
        ).date()

        end_date = datetime.strptime(
            to_date,
            '%Y-%m-%d'
        ).date()

    except ValueError:

        flash(
            'Invalid leave dates.',
            'danger'
        )

        return redirect(
            url_for('apply_leave')
        )


    # =================================================
    # DATE ORDER VALIDATION
    # =================================================

    if end_date < start_date:

        flash(
            'To Date cannot be before From Date.',
            'danger'
        )

        return redirect(
            url_for('apply_leave')
        )


    # =================================================
    # GET COLLEGE HOLIDAYS
    # =================================================

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT holiday_date
        FROM leave_holidays
    """)

    holiday_rows = cursor.fetchall()


    college_holidays = set()

    for row in holiday_rows:

        if row[0]:

            college_holidays.add(
                row[0]
            )


    # =================================================
    # CALCULATE ACTUAL LEAVE DAYS
    #
    # EXCLUDES:
    # 1. Sunday
    # 2. College holidays
    # =================================================

    days = 0

    current_date = start_date

    while current_date <= end_date:

        # Sunday = weekday 6
        if current_date.weekday() != 6:

            # Count only if it is NOT a college holiday
            if current_date not in college_holidays:

                days += 1

        current_date += timedelta(days=1)


    # =================================================
    # NO WORKING DAYS
    # =================================================

    if days <= 0:

        cursor.close()

        flash(
            'The selected dates contain no working days. Please select different dates.',
            'danger'
        )

        return redirect(
            url_for('apply_leave')
        )


    # =================================================
    # DUTY LEAVE ATTACHMENT
    # =================================================

    file = request.files.get(
        'attachment'
    )

    filename = None


    if leave_type == 'Duty':

        if not file or not file.filename:

            cursor.close()

            flash(
                'Supporting document is mandatory for Duty Leave.',
                'danger'
            )

            return redirect(
                url_for('apply_leave')
            )


    # =================================================
    # ATTACHMENT VALIDATION
    # =================================================

    if file and file.filename:

        if not allowed_file(
            file.filename
        ):

            cursor.close()

            flash(
                'Invalid file type. Upload PDF, JPG, PNG, DOC or DOCX.',
                'danger'
            )

            return redirect(
                url_for('apply_leave')
            )


        original_name = secure_filename(
            file.filename
        )


        filename = (
            str(teacher_id)
            + '_'
            + str(int(time.time()))
            + '_'
            + original_name
        )


        file.save(
            os.path.join(
                app.config['UPLOAD_FOLDER'],
                filename
            )
        )


    # =================================================
    # GET TEACHER LEAVE LIMITS
    # =================================================

    cursor.execute("""
        SELECT
            casual_leave_limit,
            medical_leave_limit,
            duty_leave_unlimited
        FROM teacher
        WHERE id=%s
    """, (
        teacher_id,
    ))

    teacher_limits = cursor.fetchone()


    if not teacher_limits:

        cursor.close()

        flash(
            'Teacher information not found.',
            'danger'
        )

        return redirect(
            url_for('home')
        )


    casual_limit = teacher_limits[0] or 0

    medical_limit = teacher_limits[1] or 0

    duty_unlimited = teacher_limits[2]


    # =================================================
    # CHECK CASUAL LEAVE BALANCE
    # =================================================

    if leave_type == 'Casual':

        cursor.execute("""
            SELECT COALESCE(SUM(days), 0)
            FROM leave_application
            WHERE teacher_id=%s
            AND leave_type='Casual'
            AND status='Approved'
        """, (
            teacher_id,
        ))

        casual_used = cursor.fetchone()[0] or 0


        casual_remaining = (
            casual_limit - casual_used
        )


        if days > casual_remaining:

            cursor.close()

            flash(
                f'Insufficient Casual Leave balance. '
                f'You have only {casual_remaining} day(s) remaining.',
                'danger'
            )

            return redirect(
                url_for('apply_leave')
            )


    # =================================================
    # CHECK MEDICAL LEAVE BALANCE
    # =================================================

    elif leave_type == 'Medical':

        cursor.execute("""
            SELECT COALESCE(SUM(days), 0)
            FROM leave_application
            WHERE teacher_id=%s
            AND leave_type='Medical'
            AND status='Approved'
        """, (
            teacher_id,
        ))

        medical_used = cursor.fetchone()[0] or 0


        medical_remaining = (
            medical_limit - medical_used
        )


        if days > medical_remaining:

            cursor.close()

            flash(
                f'Insufficient Medical Leave balance. '
                f'You have only {medical_remaining} day(s) remaining.',
                'danger'
            )

            return redirect(
                url_for('apply_leave')
            )


    # =================================================
    # DUTY LEAVE
    # =================================================

    elif leave_type == 'Duty':

        # Duty Leave is unlimited

        pass


    # =================================================
    # INSERT APPLICATION
    # =================================================

    cursor.execute("""
        INSERT INTO leave_application
        (
            teacher_id,
            leave_type,
            from_date,
            to_date,
            days,
            reason,
            adjustment,
            attachment,
            status,
            remarks,
            is_read
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            'Pending',
            NULL,
            0
        )
    """, (
        teacher_id,
        leave_type,
        from_date,
        to_date,
        days,
        reason,
        adjustment,
        filename
    ))


    mysql.connection.commit()

    cursor.close()


    # =================================================
    # SUCCESS
    # =================================================

    flash(
        f'Leave application submitted successfully! '
        f'{days} working day(s) counted.',
        'success'
    )


    return redirect(
        url_for('teacher_dashboard')
    )



# =====================================================
# DELETE PENDING LEAVE APPLICATION
# =====================================================

@app.route('/delete_leave/<int:leave_id>', methods=['POST'])
def delete_leave(leave_id):

    # Teacher must be logged in
    if 'teacher_id' not in session:
        return redirect(url_for('home'))

    teacher_id = session['teacher_id']

    cursor = mysql.connection.cursor()

    # =================================================
    # CHECK THAT THE LEAVE BELONGS TO THIS TEACHER
    # AND IS STILL PENDING
    # =================================================

    cursor.execute("""
        SELECT leave_id
        FROM leave_application
        WHERE leave_id=%s
        AND teacher_id=%s
        AND status='Pending'
    """, (
        leave_id,
        teacher_id
    ))

    leave = cursor.fetchone()

    if not leave:

        cursor.close()

        flash(
            'Leave cannot be deleted. Only your pending applications can be deleted.',
            'danger'
        )

        return redirect(
            url_for('leave_history')
        )

    # =================================================
    # DELETE
    # =================================================

    cursor.execute("""
        DELETE FROM leave_application
        WHERE leave_id=%s
        AND teacher_id=%s
        AND status='Pending'
    """, (
        leave_id,
        teacher_id
    ))

    mysql.connection.commit()

    cursor.close()

    flash(
        'Leave application deleted successfully.',
        'success'
    )

    return redirect(
        url_for('leave_history')
    )


# =====================================================
# EDIT RETURNED LEAVE APPLICATION
# =====================================================

@app.route('/edit_leave/<int:leave_id>')
def edit_leave(leave_id):

    if 'teacher_id' not in session:

        return redirect(
            url_for('home')
        )

    cursor = mysql.connection.cursor()


    # =================================================
    # GET RETURNED APPLICATION
    # =================================================

    cursor.execute("""
        SELECT
            leave_id,
            teacher_id,
            leave_type,
            from_date,
            to_date,
            days,
            reason,
            status,
            remarks,
            adjustment,
            attachment
        FROM leave_application
        WHERE leave_id=%s
        AND teacher_id=%s
    """, (
        leave_id,
        session['teacher_id']
    ))

    leave = cursor.fetchone()

    cursor.close()


    if not leave:

        flash(
            'Leave application not found.',
            'danger'
        )

        return redirect(
            url_for('teacher_dashboard')
        )


    # =================================================
    # ONLY RETURNED APPLICATION CAN BE EDITED
    # =================================================

    if leave[7] != 'Returned':

        flash(
            'Only returned applications can be edited.',
            'warning'
        )

        return redirect(
            url_for('teacher_dashboard')
        )


    return render_template(

        'edit_leave.html',

        leave=leave
    )

@app.route('/resubmit_leave/<int:leave_id>', methods=['POST'])
def resubmit_leave(leave_id):

    if 'teacher_id' not in session:
        return redirect(url_for('home'))

    teacher_id = session['teacher_id']

    leave_type = request.form.get('leave_type')
    from_date = request.form.get('from_date')
    to_date = request.form.get('to_date')
    reason = request.form.get('reason')
    adjustment = request.form.get('adjustment')

    cursor = mysql.connection.cursor()

    # Check that the application belongs to this teacher
    cursor.execute("""
        SELECT status
        FROM leave_application
        WHERE leave_id = %s AND teacher_id = %s
    """, (leave_id, teacher_id))

    leave = cursor.fetchone()

    if not leave:
        cursor.close()
        flash('Leave application not found.', 'danger')
        return redirect(url_for('teacher_dashboard'))

    if leave[0] != 'Returned':
        cursor.close()
        flash('Only returned applications can be resubmitted.', 'warning')
        return redirect(url_for('teacher_dashboard'))

    cursor.execute("""
        UPDATE leave_application
        SET leave_type = %s,
            from_date = %s,
            to_date = %s,
            reason = %s,
            adjustment = %s,
            status = 'Pending',
            remarks = NULL
        WHERE leave_id = %s AND teacher_id = %s
    """, (
        leave_type,
        from_date,
        to_date,
        reason,
        adjustment,
        leave_id,
        teacher_id
    ))

    mysql.connection.commit()
    cursor.close()

    flash('Leave application resubmitted successfully!', 'success')

    return redirect(url_for('teacher_dashboard'))

# =====================================================
# ADMIN LEAVE SETTINGS
# =====================================================

@app.route('/leave_settings', methods=['GET', 'POST'])
def leave_settings():

    # Only admin can access
    if 'admin_id' not in session:
        return redirect(url_for('home'))

    cursor = mysql.connection.cursor()

    # =================================================
    # SAVE LEAVE SETTINGS
    # =================================================

    if request.method == 'POST':

        permanent_casual = request.form.get('permanent_casual')
        permanent_medical = request.form.get('permanent_medical')

        consolidated_casual = request.form.get('consolidated_casual')
        consolidated_medical = request.form.get('consolidated_medical')

        cursor.execute("""
            UPDATE teacher
            SET
                casual_leave_limit = %s,
                medical_leave_limit = %s
            WHERE staff_type = 'Permanent'
        """, (
            permanent_casual,
            permanent_medical
        ))

        cursor.execute("""
            UPDATE teacher
            SET
                casual_leave_limit = %s,
                medical_leave_limit = %s
            WHERE staff_type = 'Consolidated'
        """, (
            consolidated_casual,
            consolidated_medical
        ))

        mysql.connection.commit()

        flash(
            'Leave settings updated successfully!',
            'success'
        )

        # Important: don't close cursor before holiday section
        # Just continue to GET data below


    # =================================================
    # GET PERMANENT SETTINGS
    # =================================================

    cursor.execute("""
        SELECT
            casual_leave_limit,
            medical_leave_limit
        FROM teacher
        WHERE staff_type = 'Permanent'
        LIMIT 1
    """)

    permanent = cursor.fetchone()


    # =================================================
    # GET CONSOLIDATED SETTINGS
    # =================================================

    cursor.execute("""
        SELECT
            casual_leave_limit,
            medical_leave_limit
        FROM teacher
        WHERE staff_type = 'Consolidated'
        LIMIT 1
    """)

    consolidated = cursor.fetchone()


    # =================================================
    # GET COLLEGE HOLIDAYS
    # =================================================

    cursor.execute("""
        SELECT
            holiday_id,
            holiday_date,
            holiday_name
        FROM leave_holidays
        ORDER BY holiday_date ASC
    """)

    holidays = cursor.fetchall()

    cursor.close()


    # =================================================
    # SETTINGS DATA
    # =================================================

    settings = {

        'permanent_casual':
            permanent[0] if permanent else 15,

        'permanent_medical':
            permanent[1] if permanent else 20,

        'consolidated_casual':
            consolidated[0] if consolidated else 15,

        'consolidated_medical':
            consolidated[1] if consolidated else 20
    }


    return render_template(
        'leave_settings.html',
        settings=settings,
        holidays=holidays
    )

# =====================================================
# ADD COLLEGE HOLIDAY
# =====================================================

@app.route('/add_holiday', methods=['POST'])
def add_holiday():

    # Only admin can add holidays
    if 'admin_id' not in session:
        return redirect(url_for('home'))

    holiday_date = request.form.get('holiday_date', '').strip()
    holiday_name = request.form.get('holiday_name', '').strip()

    # =================================================
    # VALIDATION
    # =================================================

    if not holiday_date or not holiday_name:

        flash(
            'Please enter both holiday date and holiday name.',
            'danger'
        )

        return redirect(url_for('leave_settings'))


    # =================================================
    # CHECK DATE FORMAT
    # =================================================

    try:

        holiday_date_obj = datetime.strptime(
            holiday_date,
            '%Y-%m-%d'
        ).date()

    except ValueError:

        flash(
            'Invalid holiday date.',
            'danger'
        )

        return redirect(url_for('leave_settings'))


    cursor = mysql.connection.cursor()

    try:

        # =================================================
        # CHECK IF HOLIDAY ALREADY EXISTS
        # =================================================

        cursor.execute("""
            SELECT holiday_id
            FROM leave_holidays
            WHERE holiday_date = %s
        """, (
            holiday_date_obj,
        ))

        existing = cursor.fetchone()

        if existing:

            cursor.close()

            flash(
                'A holiday already exists for this date.',
                'warning'
            )

            return redirect(
                url_for('leave_settings')
            )


        # =================================================
        # INSERT HOLIDAY
        # =================================================

        cursor.execute("""
            INSERT INTO leave_holidays
            (
                holiday_date,
                holiday_name
            )
            VALUES
            (
                %s,
                %s
            )
        """, (
            holiday_date_obj,
            holiday_name
        ))


        mysql.connection.commit()

        flash(
            'College holiday added successfully!',
            'success'
        )


    except Exception as e:

        mysql.connection.rollback()

        # Show the actual database error
        flash(
            'Error adding holiday: ' + str(e),
            'danger'
        )


    finally:

        cursor.close()


    return redirect(
        url_for('leave_settings')
    )


# =====================================================
# DELETE COLLEGE HOLIDAY
# =====================================================

@app.route('/delete_holiday/<int:holiday_id>', methods=['POST'])
def delete_holiday(holiday_id):

    if 'admin_id' not in session:
        return redirect(url_for('home'))

    cursor = mysql.connection.cursor()

    cursor.execute("""
        DELETE FROM leave_holidays
        WHERE holiday_id = %s
    """, (
        holiday_id,
    ))

    mysql.connection.commit()

    cursor.close()

    flash(
        'College holiday deleted successfully!',
        'success'
    )

    return redirect(url_for('leave_settings'))


# =====================================================
# ADMIN DASHBOARD
# =====================================================

@app.route('/admin_dashboard')
def admin_dashboard():

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )

    cursor = mysql.connection.cursor()


    # =================================================
    # TOTAL TEACHERS
    # =================================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM teacher
    """)

    total_teachers = cursor.fetchone()[0]


    # =================================================
    # PENDING
    # =================================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM leave_application
        WHERE status='Pending'
    """)

    pending = cursor.fetchone()[0]


    # =================================================
    # APPROVED
    # =================================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM leave_application
        WHERE status='Approved'
    """)

    approved = cursor.fetchone()[0]


    # =================================================
    # REJECTED
    # =================================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM leave_application
        WHERE status='Rejected'
    """)

    rejected = cursor.fetchone()[0]


    # =================================================
    # RECENT PENDING APPLICATIONS
    # =================================================

    cursor.execute("""
        SELECT
            leave_application.leave_id,
            teacher.name,
            teacher.department,
            teacher.staff_type,
            leave_application.leave_type,
            leave_application.from_date,
            leave_application.to_date,
            leave_application.days,
            leave_application.reason,
            leave_application.adjustment,
            leave_application.status
        FROM leave_application
        JOIN teacher
        ON leave_application.teacher_id = teacher.id
        WHERE leave_application.status='Pending'
        ORDER BY leave_application.leave_id DESC
    """)

    recent_leaves = cursor.fetchall()

    cursor.close()


    return render_template(

        'admin_dashboard.html',

        total_teachers=total_teachers,

        pending=pending,

        approved=approved,

        rejected=rejected,

        recent_leaves=recent_leaves
    )


# =====================================================
# ADMIN APPROVED LEAVES
# =====================================================

@app.route('/admin_approved_leaves')
def admin_approved_leaves():

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT
            leave_application.leave_id,
            teacher.name,
            teacher.department,
            teacher.staff_type,
            leave_application.leave_type,
            leave_application.from_date,
            leave_application.to_date,
            leave_application.days,
            leave_application.reason,
            leave_application.adjustment,
            leave_application.status,
            leave_application.remarks
        FROM leave_application
        JOIN teacher
        ON leave_application.teacher_id = teacher.id
        WHERE leave_application.status='Approved'
        ORDER BY leave_application.leave_id DESC
    """)

    leaves = cursor.fetchall()

    cursor.close()


    return render_template(

        'admin_approved_leaves.html',

        leaves=leaves,

        admin_name=session['admin_name']
    )


# =====================================================
# ADMIN REJECTED LEAVES
# =====================================================

@app.route('/admin_rejected_leaves')
def admin_rejected_leaves():

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT
            leave_application.leave_id,
            teacher.name,
            teacher.department,
            teacher.staff_type,
            leave_application.leave_type,
            leave_application.from_date,
            leave_application.to_date,
            leave_application.days,
            leave_application.reason,
            leave_application.adjustment,
            leave_application.status,
            leave_application.remarks
        FROM leave_application
        JOIN teacher
        ON leave_application.teacher_id = teacher.id
        WHERE leave_application.status='Rejected'
        ORDER BY leave_application.leave_id DESC
    """)

    leaves = cursor.fetchall()

    cursor.close()


    return render_template(

        'admin_rejected_leaves.html',

        leaves=leaves,

        admin_name=session['admin_name']
    )



@app.route('/admin_leave_history')
def admin_leave_history():

    if 'admin_id' not in session:
        return redirect(url_for('home'))

    cursor = mysql.connection.cursor()

    cursor.execute("""
        SELECT
            leave_application.leave_id,
            teacher.id,
            teacher.name,
            teacher.department,
            teacher.staff_type,
            leave_application.leave_type,
            leave_application.from_date,
            leave_application.to_date,
            leave_application.days,
            leave_application.reason,
            leave_application.adjustment,
            leave_application.attachment,
            leave_application.status,
            leave_application.remarks
        FROM leave_application
        JOIN teacher
        ON leave_application.teacher_id = teacher.id
        ORDER BY teacher.name, leave_application.from_date DESC
    """)

    all_leaves = cursor.fetchall()

    cursor.close()

    teacher_history = {}

    for leave in all_leaves:

        teacher_id = leave[1]

        if leave[6]:
            year = leave[6].year
        else:
            year = "Unknown"

        if teacher_id not in teacher_history:

            teacher_history[teacher_id] = {
                'name': leave[2],
                'department': leave[3],
                'staff_type': leave[4],
                'years': {}
            }

        if year not in teacher_history[teacher_id]['years']:
            teacher_history[teacher_id]['years'][year] = []

        teacher_history[teacher_id]['years'][year].append(leave)

    yearly_totals = {}

    for teacher_id, teacher_data in teacher_history.items():

        yearly_totals[teacher_id] = {}

        for year, year_leaves in teacher_data['years'].items():

            total = 0

            for leave in year_leaves:

                if leave[12] == 'Approved':
                    total += leave[8]

            yearly_totals[teacher_id][year] = total

    return render_template(
        'admin_leave_history.html',
        teacher_history=teacher_history,
        yearly_totals=yearly_totals,
        admin_name=session['admin_name']
    )

# =====================================================
# PENDING LEAVE APPLICATIONS
# =====================================================

@app.route('/pending_leave')
def pending_leave():

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )

    cursor = mysql.connection.cursor()


    # IMPORTANT:
    # attachment is included in this SELECT

    cursor.execute("""
        SELECT
            leave_application.leave_id,
            teacher.name,
            teacher.department,
            teacher.staff_type,
            leave_application.leave_type,
            leave_application.from_date,
            leave_application.to_date,
            leave_application.days,
            leave_application.reason,
            leave_application.adjustment,
            leave_application.attachment,
            leave_application.status
        FROM leave_application
        JOIN teacher
        ON leave_application.teacher_id = teacher.id
        WHERE leave_application.status='Pending'
        ORDER BY leave_application.leave_id DESC
    """)

    leaves = cursor.fetchall()

    cursor.close()


    return render_template(
        'pending_leave.html',
        leaves=leaves
    )


# =====================================================
# UPDATE LEAVE STATUS
# =====================================================

@app.route(
    '/update_leave_status',
    methods=['POST']
)
def update_leave_status():

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )

    leave_id = request.form['leave_id']

    status = request.form['status']

    remarks = request.form.get(
        'remarks',
        ''
    ).strip()


    cursor = mysql.connection.cursor()


    cursor.execute("""
        UPDATE leave_application
        SET
            status=%s,
            remarks=%s,
            is_read=0
        WHERE leave_id=%s
    """, (
        status,
        remarks,
        leave_id
    ))


    mysql.connection.commit()

    cursor.close()


    # =================================================
    # FLASH MESSAGE
    # =================================================

    if status == 'Approved':

        flash(
            'Leave application approved successfully.',
            'success'
        )

    elif status == 'Returned':

        flash(
            'Leave returned to teacher for adjustment.',
            'warning'
        )

    elif status == 'Rejected':

        flash(
            'Leave application rejected.',
            'danger'
        )


    return redirect(
        url_for('pending_leave')
    )


# =====================================================
# ADD TEACHER
# =====================================================

@app.route(
    '/add_teacher',
    methods=['GET', 'POST']
)
def add_teacher():

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )


    if request.method == 'POST':

        name = request.form['name']

        email = request.form['email']

        password = request.form['password']

        department = request.form['department']

        staff_type = request.form['staff_type']

        phone = request.form['phone']


        cursor = mysql.connection.cursor()


        # =================================================
        # CHECK EMAIL
        # =================================================

        cursor.execute("""
            SELECT id
            FROM teacher
            WHERE email=%s
        """, (
            email,
        ))

        existing_teacher = cursor.fetchone()


        if existing_teacher:

            cursor.close()

            flash(
                'Teacher with this email already exists!',
                'danger'
            )

            return redirect(
                url_for('add_teacher')
            )


        # =================================================
        # INSERT TEACHER
        # =================================================

        cursor.execute("""
            INSERT INTO teacher
            (
                name,
                email,
                phone,
                password,
                department,
                staff_type
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """, (
            name,
            email,
            phone,
            password,
            department,
            staff_type
        ))


        mysql.connection.commit()

        cursor.close()


        flash(
            'Teacher added successfully!',
            'success'
        )


        return redirect(
            url_for('admin_dashboard')
        )


    return render_template(
        'add_teacher.html'
    )


# =====================================================
# DELETE TEACHER PAGE
# =====================================================

@app.route('/delete_teacher')
def delete_teacher_page():

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )

    cursor = mysql.connection.cursor()


    cursor.execute("""
        SELECT
            id,
            name,
            email,
            department,
            staff_type
        FROM teacher
        ORDER BY name
    """)

    teachers = cursor.fetchall()

    cursor.close()


    return render_template(
        'delete_teacher.html',
        teachers=teachers
    )


# =====================================================
# DELETE TEACHER
# =====================================================

@app.route(
    '/delete_teacher/<int:teacher_id>',
    methods=['POST', 'GET']
)
def delete_teacher(teacher_id):

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )

    cursor = mysql.connection.cursor()


    try:

        # Delete teacher's leave applications first

        cursor.execute("""
            DELETE FROM leave_application
            WHERE teacher_id=%s
        """, (
            teacher_id,
        ))


        # Delete teacher

        cursor.execute("""
            DELETE FROM teacher
            WHERE id=%s
        """, (
            teacher_id,
        ))


        mysql.connection.commit()


        flash(
            'Teacher deleted successfully!',
            'success'
        )


    except Exception:

        mysql.connection.rollback()


        flash(
            'Unable to delete teacher. Please try again.',
            'danger'
        )


    finally:

        cursor.close()


    return redirect(
        url_for('delete_teacher_page')
    )


# =====================================================
# EDIT / UPDATE TEACHER
# =====================================================

@app.route(
    '/edit_teacher/<int:teacher_id>',
    methods=['GET', 'POST']
)
def edit_teacher(teacher_id):

    if 'admin_id' not in session:

        return redirect(
            url_for('home')
        )

    cursor = mysql.connection.cursor()


    # =================================================
    # UPDATE TEACHER
    # =================================================

    if request.method == 'POST':

        name = request.form['name']

        email = request.form['email']

        phone = request.form['phone']

        password = request.form['password']

        department = request.form['department']

        staff_type = request.form['staff_type']


        cursor.execute("""
            UPDATE teacher
            SET
                name=%s,
                email=%s,
                phone=%s,
                password=%s,
                department=%s,
                staff_type=%s
            WHERE id=%s
        """, (
            name,
            email,
            phone,
            password,
            department,
            staff_type,
            teacher_id
        ))


        mysql.connection.commit()

        cursor.close()


        flash(
            'Teacher information updated successfully!',
            'success'
        )


        return redirect(
            url_for('delete_teacher_page')
        )


    # =================================================
    # GET TEACHER
    # =================================================

    cursor.execute("""
        SELECT
            id,
            name,
            email,
            phone,
            password,
            department,
            staff_type
        FROM teacher
        WHERE id=%s
    """, (
        teacher_id,
    ))

    teacher = cursor.fetchone()

    cursor.close()


    if not teacher:

        flash(
            'Teacher not found.',
            'danger'
        )

        return redirect(
            url_for('delete_teacher_page')
        )


    return render_template(
        'edit_teacher.html',
        teacher=teacher
    )


# =====================================================
# LOGOUT
# =====================================================

@app.route('/logout')
def logout():

    session.clear()


    flash(
        'Logged out successfully.',
        'success'
    )


    return redirect(
        url_for('home')
    )

# =====================================================
# VIEW / DOWNLOAD UPLOADED DOCUMENT
# =====================================================

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):

    if 'admin_id' not in session and 'teacher_id' not in session:
        return redirect(url_for('home'))

    upload_folder = app.config['UPLOAD_FOLDER']

    file_path = os.path.join(upload_folder, filename)

    print("====================================")
    print("FILENAME:", filename)
    print("UPLOAD FOLDER:", upload_folder)
    print("FILE PATH:", file_path)
    print("EXISTS:", os.path.isfile(file_path))

    if os.path.isfile(file_path):
        print("FILE SIZE:", os.path.getsize(file_path), "bytes")

    print("====================================")

    if not os.path.isfile(file_path):

        flash("Document not found.", "danger")

        if 'admin_id' in session:
            return redirect(url_for('pending_leave'))

        return redirect(url_for('teacher_dashboard'))

    return send_from_directory(
        upload_folder,
        filename,
        as_attachment=False
    )
# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == '__main__':

    app.run(
        debug=True,
        host='127.0.0.1',
        port=5000
    )
