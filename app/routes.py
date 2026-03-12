from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, Response
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User, Device
from functools import wraps
import subprocess
import platform
import csv
import io

main = Blueprint('main', __name__)

# ===== DECORATEUR ADMIN =====
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Accès réservé aux administrateurs.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

# ===== PING =====
def ping_device(ip):
    try:
        param = '-n' if platform.system().lower() == 'windows' else '-c'
        result = subprocess.run(
            ['ping', param, '1', ip],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5
        )
        return 'actif' if result.returncode == 0 else 'inactif'
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return 'inconnu'


# ===== AUTH ROUTES =====
@main.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash(f'Bienvenue {user.username} !', 'success')
            return redirect(url_for('main.dashboard'))
        flash('Identifiants incorrects.', 'danger')
    return render_template('login.html')

@main.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    if request.method == 'POST':
        username = request.form['username']
        email    = request.form['email']
        password = request.form['password']
        role     = request.form.get('role', 'user')

        if User.query.filter_by(username=username).first():
            flash('Ce nom d\'utilisateur existe déjà.', 'danger')
            return redirect(url_for('main.register'))
        if User.query.filter_by(email=email).first():
            flash('Cet email est déjà utilisé.', 'danger')
            return redirect(url_for('main.register'))

        user = User(username=username, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Compte créé avec succès ! Connectez-vous.', 'success')
        return redirect(url_for('main.login'))
    return render_template('register.html')

@main.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Vous êtes déconnecté.', 'info')
    return redirect(url_for('main.login'))

# ===== DASHBOARD =====
@main.route('/dashboard')
@login_required
def dashboard():
    devices = Device.query.all()
    total    = len(devices)
    actifs   = len([d for d in devices if d.status == 'actif'])
    inactifs = len([d for d in devices if d.status == 'inactif'])
    inconnus = len([d for d in devices if d.status == 'inconnu'])

    types = {}
    for d in devices:
        types[d.type] = types.get(d.type, 0) + 1

    return render_template('dashboard.html',
        devices=devices,
        total=total,
        actifs=actifs,
        inactifs=inactifs,
        inconnus=inconnus,
        types=types
    )

# ===== DEVICE ROUTES =====
@main.route('/')
@login_required
def index():
    search        = request.args.get('search', '')
    filter_type   = request.args.get('type', '')
    filter_status = request.args.get('status', '')

    query = Device.query

    if search:
        query = query.filter(
            db.or_(
                Device.name.ilike(f'%{search}%'),
                Device.ip.ilike(f'%{search}%'),
                Device.location.ilike(f'%{search}%')
            )
        )
    if filter_type:
        query = query.filter(Device.type == filter_type)
    if filter_status:
        query = query.filter(Device.status == filter_status)

    devices   = query.all()
    all_types = db.session.query(Device.type).distinct().all()
    all_types = [t[0] for t in all_types]

    return render_template('index.html',
        devices=devices,
        search=search,
        filter_type=filter_type,
        filter_status=filter_status,
        all_types=all_types
    )

@main.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_device():
    if request.method == 'POST':
        name     = request.form['name']
        ip       = request.form['ip']
        type     = request.form['type']
        location = request.form['location']
        status   = ping_device(ip)
        device   = Device(name=name, ip=ip, type=type,
                         location=location, status=status)
        db.session.add(device)
        db.session.commit()
        flash(f'Équipement {name} ajouté avec succès !', 'success')
        return redirect(url_for('main.index'))
    return render_template('add_device.html')

@main.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_device(id):
    device = Device.query.get_or_404(id)
    if request.method == 'POST':
        device.name     = request.form['name']
        device.ip       = request.form['ip']
        device.type     = request.form['type']
        device.location = request.form['location']
        device.status   = ping_device(device.ip)
        db.session.commit()
        flash(f'Équipement {device.name} modifié !', 'success')
        return redirect(url_for('main.index'))
    return render_template('edit_device.html', device=device)

@main.route('/delete/<int:id>')
@login_required
@admin_required
def delete_device(id):
    device = Device.query.get_or_404(id)
    db.session.delete(device)
    db.session.commit()
    flash(f'Équipement {device.name} supprimé !', 'warning')
    return redirect(url_for('main.index'))

@main.route('/ping/<int:id>')
@login_required
@admin_required
def ping(id):
    device = Device.query.get_or_404(id)
    device.status = ping_device(device.ip)
    db.session.commit()
    flash(f'Statut de {device.name} : {device.status}', 'info')
    return redirect(url_for('main.index'))

# ===== EXPORT CSV =====
@main.route('/export')
@login_required
def export_csv():
    devices = Device.query.all()
    output  = io.StringIO()
    writer  = csv.writer(output)

    writer.writerow(['ID', 'Nom', 'Adresse IP', 'Type', 'Localisation', 'Statut', 'Ajouté le'])

    for device in devices:
        writer.writerow([
            device.id,
            device.name,
            device.ip,
            device.type,
            device.location,
            device.status,
            device.added_at.strftime('%d/%m/%Y %H:%M')
        ])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=inventaire_reseau.csv'}
    )