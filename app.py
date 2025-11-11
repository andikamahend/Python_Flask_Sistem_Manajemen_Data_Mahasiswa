import os
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from itertools import count
from functools import wraps 

# Inisialisasi Aplikasi Flask
app = Flask(__name__)
# Kunci rahasia untuk sesi (diambil dari materi)
app.secret_key = "dev-secret"

# --- Data In-Memory Mahasiswa (Sistem CRUD) ---
# Menggunakan list in-memory dan counter seperti contoh materi
_mhs_id_counter = count(1)
mahasiswa = [] # tiap item: {"id": int, "nim": str, "nama": str, "prodi": str}

# Seed contoh data mahasiswa
mahasiswa.extend([
    {"id": next(_mhs_id_counter), "nim": "23A31001", "nama": "Andika Mahendra", "prodi": "Teknik Informatika"},
    {"id": next(_mhs_id_counter), "nim": "23A31002", "nama": "Budi Santoso", "prodi": "Sistem Informasi"},
])


# --- Data In-Memory Pengguna (Login/Register Sederhana) ---
users = {
    "user1": {"password": "pass1", "nama": "Admin UDB"}
}

# --- Middleware untuk Cek Session ---
# Fungsi ini dijalankan sebelum setiap request
@app.before_request
def load_logged_in_user():
    user = session.get('username')
    # Simpan data user ke objek global 'g' Flask
    if user is None:
        g.user = None
    else:
        g.user = users.get(user, {"nama": user}) # Ambil data user dari dict, atau buat sementara


# --- Route Autentikasi dan Halaman Dasar ---

# Route Beranda
@app.route('/')
def beranda():
    # Jika sudah login, tampilkan nama, jika belum, tampilkan 'Pengunjung'
    nama = g.user["nama"] if g.user else "Pengunjung"
    return render_template('index.html', nama=nama)

# Route Profil (Membutuhkan Login)
@app.route('/profil')
def profil():
    if g.user is None:
        flash("Silakan login untuk mengakses halaman Profil.", "error")
        return redirect(url_for('login'))
    return render_template('profil.html', user=g.user)

# Route Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        
        user_data = users.get(username)
        
        if user_data and user_data["password"] == password:
            session['username'] = username # Set session
            flash(f"Selamat datang, {user_data['nama']}!", "success")
            return redirect(url_for('beranda'))
        else:
            flash("Username atau Password salah.", "error")

    return render_template('login.html')

# Route Register (Pendaftaran Pengguna Baru Sederhana)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        nama = request.form['nama'].strip()
        
        if not username or not password or not nama:
             flash("Semua field harus diisi.", "error")
             return redirect(url_for('register'))
        
        if username in users:
            flash("Username sudah terdaftar.", "error")
            return redirect(url_for('register'))
        
        users[username] = {"password": password, "nama": nama}
        flash("Registrasi berhasil. Silakan Login.", "success")
        return redirect(url_for('login'))
        
    return render_template('register.html')

# Route Logout
@app.route('/logout')
def logout():
    session.pop('username', None)
    flash("Anda telah logout.", "success")
    return redirect(url_for('beranda'))


# --- Route CRUD Mahasiswa ---
# PENTING: Decorator ini sudah diperbaiki dengan @wraps(view)
def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Anda harus login untuk mengakses Data Mahasiswa.", "error")
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped_view


# Read (List Mahasiswa)
# Route /mahasiswa (mirip /barang di materi)
@app.route("/mahasiswa")
@login_required
def list_mahasiswa():
    q = request.args.get("q", "").strip().lower()
    
    if q:
        # Filter berdasarkan NIM atau Nama
        filtered_mhs = [mhs for mhs in mahasiswa if q in mhs["nama"].lower() or q in mhs["nim"].lower()]
    else:
        filtered_mhs = mahasiswa
        
    # Kirim hasil filter atau semua data ke template list_mhs.html
    return render_template("list_mhs.html", mahasiswa=filtered_mhs, q=q, title="Daftar Mahasiswa")

# Create - Tampilkan Form (GET)
@app.route("/mahasiswa/tambah", methods=["GET"])
@login_required
def add_form():
    return render_template("form_mhs.html", mode="create", item=None, title="Tambah Mahasiswa")

# Create - Terima dan Simpan Data (POST)
@app.route("/mahasiswa/tambah", methods=["POST"])
@login_required
def add_submit():
    try:
        nim = request.form["nim"].strip()
        nama = request.form["nama"].strip()
        prodi = request.form["prodi"].strip()
        
        if not nim or not nama or not prodi:
            raise ValueError("Semua field (NIM, Nama, Prodi) tidak boleh kosong.")
            
        # Cek NIM unik
        if any(mhs["nim"] == nim for mhs in mahasiswa):
            raise ValueError(f"NIM {nim} sudah terdaftar.")

    except Exception as e:
        flash(f"Gagal menambah data: {e}", "error")
        return redirect(url_for("add_form"))

    # Buat Item Baru
    mhs_item = {
        "id": next(_mhs_id_counter),
        "nim": nim,
        "nama": nama,
        "prodi": prodi
    }
    mahasiswa.append(mhs_item)
    
    flash("Mahasiswa berhasil ditambahkan.", "success")
    return redirect(url_for("list_mahasiswa"))

# Update - Tampilkan Form Edit (GET)
@app.route("/mahasiswa/<int:mhs_id>/edit", methods=["GET"])
@login_required
def edit_form(mhs_id):
    # Cari item berdasarkan ID
    item = next((mhs for mhs in mahasiswa if mhs["id"] == mhs_id), None)

    if not item:
        flash("Mahasiswa tidak ditemukan.", "error")
        return redirect(url_for("list_mahasiswa"))

    return render_template("form_mhs.html", mode="edit", item=item, title="Edit Mahasiswa")


# Update - Terima dan Simpan Perubahan (POST)
@app.route("/mahasiswa/<int:mhs_id>/edit", methods=["POST"])
@login_required
def edit_submit(mhs_id):
    item = next((mhs for mhs in mahasiswa if mhs["id"] == mhs_id), None)
    
    if not item:
        flash("Mahasiswa tidak ditemukan.", "error")
        return redirect(url_for("list_mahasiswa"))
        
    try:
        nim = request.form["nim"].strip()
        nama = request.form["nama"].strip()
        prodi = request.form["prodi"].strip()
        
        if not nim or not nama or not prodi:
            raise ValueError("Semua field (NIM, Nama, Prodi) tidak boleh kosong.")
            
        # Cek NIM unik (kecuali NIM milik item saat ini)
        if any(mhs["nim"] == nim and mhs["id"] != mhs_id for mhs in mahasiswa):
            raise ValueError(f"NIM {nim} sudah terdaftar pada mahasiswa lain.")

    except Exception as e:
        flash(f"Gagal mengubah data: {e}", "error")
        return redirect(url_for("edit_form", mhs_id=mhs_id))

    # Edit Item Lama
    item.update({
        "nim": nim,
        "nama": nama,
        "prodi": prodi
    })
    
    flash("Mahasiswa berhasil diperbarui.", "success")
    return redirect(url_for("list_mahasiswa"))


# Delete - Hapus Item (POST)
@app.route("/mahasiswa/<int:mhs_id>/hapus", methods=["POST"])
@login_required
def delete_item(mhs_id):
    # Cari Index Item
    idx = next((i for i, mhs in enumerate(mahasiswa) if mhs["id"] == mhs_id), None)

    if idx is None:
        flash("Mahasiswa tidak ditemukan.", "error")
    else:
        # Hapus Item dari list
        mahasiswa.pop(idx)
        flash("Mahasiswa berhasil dihapus.", "success")
        
    return redirect(url_for("list_mahasiswa"))


if __name__ == '__main__':
    # Pastikan untuk mengatur FLASK_APP=app.py dan FLASK_DEBUG=1 sebelum menjalankan 'flask run'
    # Jika dijalankan langsung dari file:
    app.run(debug=True)