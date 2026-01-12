import sqlite3
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import os
import csv
from tkinter import font
import locale

try:
    locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
except:
    pass

# Xóa cơ sở dữ liệu nếu tồn tại (cho mục đích phát triển/testing)
if os.path.exists("xep_lich_hoc.db"):
    os.remove("xep_lich_hoc.db")
    
# Tạo cơ sở dữ liệu mặc định
def create_database():
    with sqlite3.connect("xep_lich_hoc.db") as conn:
        cursor = conn.cursor()

        # Bảng môn học
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS MonHoc (
            ma_mon TEXT PRIMARY KEY,
            ten_mon TEXT NOT NULL,
            can_phong_may INTEGER CHECK(can_phong_may IN (0, 1)),
            so_tin_chi INTEGER CHECK(so_tin_chi > 0),
            loai_mon TEXT CHECK(loai_mon IN ('Bắt buộc', 'Tự chọn'))
        )
        ''')

        # Bảng lớp học
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Lop (
            id_lop INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_lop TEXT NOT NULL,
            so_luong INTEGER CHECK(so_luong > 0),
            ma_mon TEXT NOT NULL,
            FOREIGN KEY(ma_mon) REFERENCES MonHoc(ma_mon) ON DELETE CASCADE
        )
        ''')

        # Bảng phòng học
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Phong (
            ma_phong TEXT PRIMARY KEY,
            suc_chua INTEGER CHECK(suc_chua > 0),
            loai_phong TEXT CHECK(loai_phong IN ('Phong May', 'Phong Hoc'))
        )
        ''')

        # Bảng giảng viên
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS GiangVien (
            id_gv INTEGER PRIMARY KEY AUTOINCREMENT,
            ten TEXT NOT NULL,
            day_mon TEXT NOT NULL,
            thoi_gian_bat_dau TEXT NOT NULL,
            thoi_gian_ket_thuc TEXT NOT NULL,
            ngay TEXT CHECK(ngay IN ('Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật')),
            FOREIGN KEY(day_mon) REFERENCES MonHoc(ma_mon) ON DELETE CASCADE
        )
        ''')

        # Bảng thời gian học
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS ThoiGian (
            id_time INTEGER PRIMARY KEY AUTOINCREMENT,
            gio_bat_dau TEXT NOT NULL,
            gio_ket_thuc TEXT NOT NULL,
            ngay TEXT CHECK(ngay IN ('Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật')),
            CHECK(gio_bat_dau < gio_ket_thuc)
        )
        ''')

        # Bảng lịch học
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS LichHoc (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_lop TEXT NOT NULL,
            ma_phong TEXT NOT NULL,
            ten_gv TEXT NOT NULL,
            ma_mon TEXT NOT NULL,
            thoi_gian TEXT NOT NULL,
            thu TEXT CHECK(thu IN ('Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật')),
            FOREIGN KEY(ma_lop) REFERENCES Lop(ma_lop) ON DELETE CASCADE,
            FOREIGN KEY(ma_phong) REFERENCES Phong(ma_phong) ON DELETE CASCADE,
            FOREIGN KEY(ma_mon) REFERENCES MonHoc(ma_mon) ON DELETE CASCADE,
            FOREIGN KEY(ten_gv) REFERENCES GiangVien(ten) ON DELETE CASCADE
        )
        ''')

        # Trigger kiểm tra trùng lịch và giờ giảng viên
        cursor.execute('''
        CREATE TRIGGER IF NOT EXISTS kiem_tra_trung_lich
        BEFORE INSERT ON LichHoc
        FOR EACH ROW
        BEGIN
            -- Kiểm tra trùng phòng
            SELECT RAISE(ABORT, 'Trùng lịch học: Phòng đã có lớp khác')
            WHERE EXISTS (
                SELECT 1 FROM LichHoc
                WHERE ma_phong = NEW.ma_phong AND thu = NEW.thu
                AND (
                    (thoi_gian BETWEEN NEW.thoi_gian AND NEW.thoi_gian) OR
                    (NEW.thoi_gian BETWEEN thoi_gian AND thoi_gian)
                )
            );
            
            -- Kiểm tra giảng viên có bị trùng lịch
            SELECT RAISE(ABORT, 'Giảng viên bị trùng lịch')
            WHERE EXISTS (
                SELECT 1 FROM LichHoc
                WHERE ten_gv = NEW.ten_gv AND thu = NEW.thu
                AND (
                    (thoi_gian BETWEEN NEW.thoi_gian AND NEW.thoi_gian) OR
                    (NEW.thoi_gian BETWEEN thoi_gian AND thoi_gian)
                )
            );
            
            -- Kiểm tra giảng viên có dạy trong khung giờ này không
            SELECT RAISE(ABORT, 'Giảng viên không dạy trong khung giờ này')
            WHERE NOT EXISTS (
                SELECT 1 FROM GiangVien
                WHERE ten = NEW.ten_gv AND ngay = NEW.thu
                AND (
                    (NEW.thoi_gian BETWEEN thoi_gian_bat_dau AND thoi_gian_ket_thuc) OR
                    (thoi_gian_bat_dau BETWEEN SUBSTR(NEW.thoi_gian, 1, 5) AND SUBSTR(NEW.thoi_gian, 7, 5))
                )
            );
        END;
        ''')

# Nhập phòng học
def nhap_phong():
    input_window = tk.Toplevel()
    input_window.title("Nhập Phòng Học")
    input_window.configure(bg="#f0f0f0")

    def validate_input():
        ma_phong = entry_ma_phong.get().strip()
        suc_chua = entry_suc_chua.get().strip()
        loai_phong = combo_loai_phong.get()

        if not ma_phong:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập mã phòng!")
            return False

        if not suc_chua.isdigit() or int(suc_chua) <= 0:
            messagebox.showwarning("Cảnh báo", "Sức chứa phải là số nguyên dương (> 0)!")
            return False

        if not loai_phong:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn loại phòng!")
            return False

        return True

    def them_phong():
        if not validate_input():
            return

        ma_phong = entry_ma_phong.get().strip()
        suc_chua = int(entry_suc_chua.get())
        loai_phong = combo_loai_phong.get()

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO Phong (ma_phong, suc_chua, loai_phong) VALUES (?, ?, ?)", 
                             (ma_phong, suc_chua, loai_phong))
                messagebox.showinfo("Thông báo", "Thêm phòng thành công!")
                input_window.destroy()
        except sqlite3.IntegrityError:
            messagebox.showwarning("Cảnh báo", "Mã phòng đã tồn tại trong cơ sở dữ liệu!")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi thêm phòng: {str(e)}")

    ttk.Label(input_window, text="Mã phòng:", background="#f0f0f0").grid(row=0, column=0, padx=10, pady=5)
    entry_ma_phong = ttk.Entry(input_window)
    entry_ma_phong.grid(row=0, column=1, padx=10, pady=5)
    
    ttk.Label(input_window, text="Sức chứa:", background="#f0f0f0").grid(row=1, column=0, padx=10, pady=5)
    entry_suc_chua = ttk.Entry(input_window)
    entry_suc_chua.grid(row=1, column=1, padx=10, pady=5)
    
    ttk.Label(input_window, text="Loại phòng:", background="#f0f0f0").grid(row=2, column=0, padx=10, pady=5)
    combo_loai_phong = ttk.Combobox(input_window, values=["Phong May", "Phong Hoc"], state="readonly")
    combo_loai_phong.grid(row=2, column=1, padx=10, pady=5)

    btn_frame = ttk.Frame(input_window)
    btn_frame.grid(row=3, columnspan=2, pady=10)
    
    ttk.Button(btn_frame, text="Thêm phòng", command=them_phong).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Hủy", command=input_window.destroy).pack(side=tk.LEFT, padx=5)

# Nhập môn học
def nhap_mon_hoc():
    input_window = tk.Toplevel()
    input_window.title("Nhập Môn Học")
    input_window.configure(bg="#f0f0f0")
    input_window.resizable(False, False)

    def validate_input():
        ma_mon = entry_ma_mon.get().strip()
        ten_mon = entry_ten_mon.get().strip()
        so_tin_chi = entry_so_tin_chi.get().strip()
        loai_mon = combo_loai_mon.get()

        if not ma_mon:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập mã môn học!")
            return False

        if not ten_mon:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập tên môn học!")
            return False

        if not so_tin_chi.isdigit() or int(so_tin_chi) <= 0:
            messagebox.showwarning("Cảnh báo", "Số tín chỉ phải là số nguyên dương!")
            return False

        if not loai_mon:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn loại môn!")
            return False

        return True

    def luu_mon_hoc():
        if not validate_input():
            return

        ma_mon = entry_ma_mon.get().strip()
        ten_mon = entry_ten_mon.get().strip()
        so_tin_chi = int(entry_so_tin_chi.get())
        can_phong_may = var_can_phong_may.get()
        loai_mon = combo_loai_mon.get()

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO MonHoc (ma_mon, ten_mon, can_phong_may, so_tin_chi, loai_mon) 
                    VALUES (?, ?, ?, ?, ?)
                """, (ma_mon, ten_mon, can_phong_may, so_tin_chi, loai_mon))
                messagebox.showinfo("Thông báo", "Thêm môn học thành công!")
                input_window.destroy()
        except sqlite3.IntegrityError:
            messagebox.showwarning("Cảnh báo", "Mã môn học đã tồn tại trong cơ sở dữ liệu!")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi thêm môn học: {str(e)}")

    frame_main = ttk.Frame(input_window, padding="10")
    frame_main.pack(fill=tk.BOTH, expand=True)

    ttk.Label(frame_main, text="Mã môn học:", background="#f0f0f0").grid(row=0, column=0, padx=10, pady=5, sticky=tk.W)
    entry_ma_mon = ttk.Entry(frame_main, width=30)
    entry_ma_mon.grid(row=0, column=1, padx=10, pady=5)

    ttk.Label(frame_main, text="Tên môn học:", background="#f0f0f0").grid(row=1, column=0, padx=10, pady=5, sticky=tk.W)
    entry_ten_mon = ttk.Entry(frame_main, width=30)
    entry_ten_mon.grid(row=1, column=1, padx=10, pady=5)

    ttk.Label(frame_main, text="Số tín chỉ:", background="#f0f0f0").grid(row=2, column=0, padx=10, pady=5, sticky=tk.W)
    entry_so_tin_chi = ttk.Entry(frame_main, width=30)
    entry_so_tin_chi.grid(row=2, column=1, padx=10, pady=5)

    ttk.Label(frame_main, text="Loại môn:", background="#f0f0f0").grid(row=3, column=0, padx=10, pady=5, sticky=tk.W)
    combo_loai_mon = ttk.Combobox(frame_main, values=["Bắt buộc", "Tự chọn"], state="readonly", width=27)
    combo_loai_mon.grid(row=3, column=1, padx=10, pady=5)

    var_can_phong_may = tk.IntVar()
    ttk.Checkbutton(frame_main, text="Cần phòng máy", variable=var_can_phong_may).grid(row=4, column=1, padx=10, pady=5, sticky=tk.W)

    frame_buttons = ttk.Frame(frame_main)
    frame_buttons.grid(row=5, columnspan=2, pady=10)

    ttk.Button(frame_buttons, text="Lưu Môn Học", command=luu_mon_hoc).pack(side=tk.LEFT, padx=5)
    ttk.Button(frame_buttons, text="Hủy", command=input_window.destroy).pack(side=tk.LEFT, padx=5)

# Nhập thời gian học
def nhap_thoi_gian():
    input_window = tk.Toplevel()
    input_window.title("Nhập Thời Gian Học")
    input_window.configure(bg="#f0f0f0")
    input_window.resizable(False, False)

    def validate_time(time_str):
        try:
            datetime.strptime(time_str, "%H:%M")
            return True
        except ValueError:
            return False

    def luu_thoi_gian():
        gio_bat_dau = entry_gio_bat_dau.get().strip()
        gio_ket_thuc = entry_gio_ket_thuc.get().strip()
        
        if not validate_time(gio_bat_dau):
            messagebox.showwarning("Cảnh báo", "Giờ bắt đầu không hợp lệ! Vui lòng nhập theo định dạng HH:MM")
            return
            
        if not validate_time(gio_ket_thuc):
            messagebox.showwarning("Cảnh báo", "Giờ kết thúc không hợp lệ! Vui lòng nhập theo định dạng HH:MM")
            return
            
        try:
            gio_bat_dau_dt = datetime.strptime(gio_bat_dau, "%H:%M")
            gio_ket_thuc_dt = datetime.strptime(gio_ket_thuc, "%H:%M")
            if gio_bat_dau_dt >= gio_ket_thuc_dt:
                messagebox.showwarning("Cảnh báo", "Giờ bắt đầu phải nhỏ hơn giờ kết thúc!")
                return
        except ValueError:
            messagebox.showwarning("Cảnh báo", "Định dạng giờ không hợp lệ. Vui lòng nhập theo định dạng HH:MM.")
            return
        
        selected_days = [day_listbox.get(i) for i in day_listbox.curselection()]
        if not selected_days:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn ít nhất một ngày!")
            return
        
        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                for ngay in selected_days:
                    cursor.execute("""
                        INSERT INTO ThoiGian (gio_bat_dau, gio_ket_thuc, ngay) 
                        VALUES (?, ?, ?)
                    """, (gio_bat_dau, gio_ket_thuc, ngay))
                messagebox.showinfo("Thông báo", "Đã lưu thời gian thành công!")
                input_window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi lưu thời gian: {str(e)}")
    
    frame_main = ttk.Frame(input_window, padding="10")
    frame_main.pack(fill=tk.BOTH, expand=True)

    ttk.Label(frame_main, text="Giờ bắt đầu (HH:MM):", background="#f0f0f0").grid(row=0, column=0, padx=10, pady=5, sticky=tk.W)
    entry_gio_bat_dau = ttk.Entry(frame_main, width=15)
    entry_gio_bat_dau.grid(row=0, column=1, padx=10, pady=5, sticky=tk.W)
    entry_gio_bat_dau.insert(0, "07:00")
    
    ttk.Label(frame_main, text="Giờ kết thúc (HH:MM):", background="#f0f0f0").grid(row=1, column=0, padx=10, pady=5, sticky=tk.W)
    entry_gio_ket_thuc = ttk.Entry(frame_main, width=15)
    entry_gio_ket_thuc.grid(row=1, column=1, padx=10, pady=5, sticky=tk.W)
    entry_gio_ket_thuc.insert(0, "09:00")

    ttk.Label(frame_main, text="Chọn ngày:", background="#f0f0f0").grid(row=2, column=0, padx=10, pady=5, sticky=tk.W)
    
    frame_days = ttk.Frame(frame_main)
    frame_days.grid(row=2, column=1, padx=10, pady=5, sticky=tk.W)
    
    day_listbox = tk.Listbox(frame_days, selectmode=tk.MULTIPLE, height=7, width=15)
    scrollbar = ttk.Scrollbar(frame_days, orient="vertical", command=day_listbox.yview)
    day_listbox.configure(yscrollcommand=scrollbar.set)
    
    days = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
    for day in days:
        day_listbox.insert(tk.END, day)
    
    day_listbox.pack(side=tk.LEFT, fill=tk.Y)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    frame_buttons = ttk.Frame(frame_main)
    frame_buttons.grid(row=3, columnspan=2, pady=10)

    ttk.Button(frame_buttons, text="Lưu thời gian", command=luu_thoi_gian).pack(side=tk.LEFT, padx=5)
    ttk.Button(frame_buttons, text="Hủy", command=input_window.destroy).pack(side=tk.LEFT, padx=5)

# Nhập giảng viên
def nhap_giang_vien():
    input_window = tk.Toplevel()
    input_window.title("Nhập Giảng Viên")
    input_window.configure(bg="#f0f0f0")
    input_window.resizable(False, False)

    try:
        with sqlite3.connect("xep_lich_hoc.db") as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT ma_mon FROM MonHoc")
            danh_sach_mon = [row[0] for row in cursor.fetchall()]
            
            if not danh_sach_mon:
                messagebox.showwarning("Cảnh báo", "Chưa có môn học nào trong cơ sở dữ liệu! Vui lòng nhập môn học trước.")
                input_window.destroy()
                return
    except Exception as e:
        messagebox.showerror("Lỗi", f"Không thể kết nối cơ sở dữ liệu: {str(e)}")
        input_window.destroy()
        return

    selected_mon = set()
    selected_days = set()

    def update_mon_selection(event=None):
        selected_mon.clear()
        selected_mon.update(mon_listbox.get(i) for i in mon_listbox.curselection())

    def update_day_selection(event=None):
        selected_days.clear()
        selected_days.update(day_listbox.get(i) for i in day_listbox.curselection())

    def validate_time(time_str):
        try:
            datetime.strptime(time_str, "%H:%M")
            return True
        except ValueError:
            return False

    def them_giang_vien():
        update_mon_selection()
        update_day_selection()

        ten_gv = entry_ten_gv.get().strip()
        thoi_gian_bat_dau = entry_thoi_gian_bat_dau.get().strip()
        thoi_gian_ket_thuc = entry_thoi_gian_ket_thuc.get().strip()

        if not ten_gv:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập tên giảng viên!")
            return
            
        if not validate_time(thoi_gian_bat_dau):
            messagebox.showwarning("Cảnh báo", "Thời gian bắt đầu không hợp lệ! Vui lòng nhập theo định dạng HH:MM")
            return
            
        if not validate_time(thoi_gian_ket_thuc):
            messagebox.showwarning("Cảnh báo", "Thời gian kết thúc không hợp lệ! Vui lòng nhập theo định dạng HH:MM")
            return

        try:
            gio_bat_dau = datetime.strptime(thoi_gian_bat_dau, "%H:%M")
            gio_ket_thuc = datetime.strptime(thoi_gian_ket_thuc, "%H:%M")
            if gio_bat_dau >= gio_ket_thuc:
                messagebox.showwarning("Cảnh báo", "Thời gian bắt đầu phải nhỏ hơn thời gian kết thúc!")
                return
        except ValueError:
            messagebox.showwarning("Cảnh báo", "Định dạng thời gian không hợp lệ. Vui lòng nhập theo định dạng HH:MM.")
            return
        
        if not selected_days:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn ít nhất một ngày!")
            return

        if not selected_mon:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn ít nhất một môn học!")
            return

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                for ngay in selected_days:
                    for ma_mon in selected_mon:
                        cursor.execute("""
                            INSERT INTO GiangVien (ten, day_mon, thoi_gian_bat_dau, thoi_gian_ket_thuc, ngay)
                            VALUES (?, ?, ?, ?, ?)
                        """, (ten_gv, ma_mon, thoi_gian_bat_dau, thoi_gian_ket_thuc, ngay))
                messagebox.showinfo("Thông báo", "Thêm giảng viên thành công!")
                input_window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi thêm giảng viên: {str(e)}")

    frame_main = ttk.Frame(input_window, padding="10")
    frame_main.pack(fill=tk.BOTH, expand=True)

    ttk.Label(frame_main, text="Tên giảng viên:", background="#f0f0f0").grid(row=0, column=0, padx=10, pady=5, sticky=tk.W)
    entry_ten_gv = ttk.Entry(frame_main, width=30)
    entry_ten_gv.grid(row=0, column=1, padx=10, pady=5)

    frame_mon = ttk.LabelFrame(frame_main, text="Chọn môn dạy (Ctrl+Click để chọn nhiều)", padding="5")
    frame_mon.grid(row=1, column=0, columnspan=2, padx=10, pady=5, sticky="ew")

    mon_listbox = tk.Listbox(frame_mon, selectmode=tk.MULTIPLE, height=5, exportselection=False)
    scrollbar_mon = ttk.Scrollbar(frame_mon, orient="vertical", command=mon_listbox.yview)
    mon_listbox.configure(yscrollcommand=scrollbar_mon.set)

    for mon in danh_sach_mon:
        mon_listbox.insert(tk.END, mon)

    mon_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar_mon.pack(side=tk.RIGHT, fill=tk.Y)
    mon_listbox.bind("<<ListboxSelect>>", update_mon_selection)

    ttk.Label(frame_main, text="Thời gian bắt đầu (HH:MM):", background="#f0f0f0").grid(row=2, column=0, padx=10, pady=5, sticky=tk.W)
    entry_thoi_gian_bat_dau = ttk.Entry(frame_main, width=15)
    entry_thoi_gian_bat_dau.grid(row=2, column=1, padx=10, pady=5, sticky=tk.W)
    entry_thoi_gian_bat_dau.insert(0, "07:00")

    ttk.Label(frame_main, text="Thời gian kết thúc (HH:MM):", background="#f0f0f0").grid(row=3, column=0, padx=10, pady=5, sticky=tk.W)
    entry_thoi_gian_ket_thuc = ttk.Entry(frame_main, width=15)
    entry_thoi_gian_ket_thuc.grid(row=3, column=1, padx=10, pady=5, sticky=tk.W)
    entry_thoi_gian_ket_thuc.insert(0, "09:00")

    frame_days = ttk.LabelFrame(frame_main, text="Chọn ngày (Ctrl+Click để chọn nhiều)", padding="5")
    frame_days.grid(row=4, column=0, columnspan=2, padx=10, pady=5, sticky="ew")

    day_listbox = tk.Listbox(frame_days, selectmode=tk.MULTIPLE, height=7, exportselection=False)
    scrollbar_day = ttk.Scrollbar(frame_days, orient="vertical", command=day_listbox.yview)
    day_listbox.configure(yscrollcommand=scrollbar_day.set)

    days = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
    for day in days:
        day_listbox.insert(tk.END, day)

    day_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar_day.pack(side=tk.RIGHT, fill=tk.Y)
    day_listbox.bind("<<ListboxSelect>>", update_day_selection)

    frame_buttons = ttk.Frame(frame_main)
    frame_buttons.grid(row=5, columnspan=2, pady=10)

    ttk.Button(frame_buttons, text="Thêm giảng viên", command=them_giang_vien).pack(side=tk.LEFT, padx=5)
    ttk.Button(frame_buttons, text="Hủy", command=input_window.destroy).pack(side=tk.LEFT, padx=5)

# Nhập lớp học
def nhap_lop():
    input_window = tk.Toplevel()
    input_window.title("Nhập Lớp Học")
    input_window.configure(bg="#f0f0f0")
    input_window.resizable(False, False)

    try:
        with sqlite3.connect("xep_lich_hoc.db") as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT ma_mon FROM MonHoc")
            danh_sach_mon = cursor.fetchall()
            
            if not danh_sach_mon:
                messagebox.showwarning("Cảnh báo", "Chưa có môn học nào trong cơ sở dữ liệu! Vui lòng nhập môn học trước.")
                input_window.destroy()
                return
    except Exception as e:
        messagebox.showerror("Lỗi", f"Không thể kết nối cơ sở dữ liệu: {str(e)}")
        input_window.destroy()
        return

    def validate_input():
        ma_lop = entry_ma_lop.get().strip()
        so_luong = entry_so_luong.get().strip()
        
        if not ma_lop:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập mã lớp!")
            return False

        if not so_luong.isdigit() or int(so_luong) <= 0:
            messagebox.showwarning("Cảnh báo", "Số lượng sinh viên phải là số nguyên dương (> 0)!")
            return False

        selected_mon = [mon_listbox.get(i) for i in mon_listbox.curselection()]
        if not selected_mon:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn ít nhất một môn học!")
            return False

        return True

    def them_lop():
        if not validate_input():
            return

        ma_lop = entry_ma_lop.get().strip()
        so_luong = int(entry_so_luong.get())
        selected_mon = [mon_listbox.get(i) for i in mon_listbox.curselection()]

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                for ma_mon in selected_mon:
                    cursor.execute("""
                        INSERT INTO Lop (ma_lop, so_luong, ma_mon) 
                        VALUES (?, ?, ?)
                    """, (ma_lop, so_luong, ma_mon))
                messagebox.showinfo("Thông báo", "Thêm lớp thành công!")
                input_window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi thêm lớp: {str(e)}")

    frame_main = ttk.Frame(input_window, padding="10")
    frame_main.pack(fill=tk.BOTH, expand=True)

    ttk.Label(frame_main, text="Mã lớp:", background="#f0f0f0").grid(row=0, column=0, padx=10, pady=5, sticky=tk.W)
    entry_ma_lop = ttk.Entry(frame_main, width=30)
    entry_ma_lop.grid(row=0, column=1, padx=10, pady=5)

    ttk.Label(frame_main, text="Số lượng sinh viên:", background="#f0f0f0").grid(row=1, column=0, padx=10, pady=5, sticky=tk.W)
    entry_so_luong = ttk.Entry(frame_main, width=30)
    entry_so_luong.grid(row=1, column=1, padx=10, pady=5)

    frame_mon = ttk.LabelFrame(frame_main, text="Chọn Mã Môn (có thể chọn nhiều)", padding="5")
    frame_mon.grid(row=2, column=0, columnspan=2, padx=10, pady=5, sticky="ew")

    mon_listbox = tk.Listbox(frame_mon, selectmode=tk.MULTIPLE, height=5)
    scrollbar = ttk.Scrollbar(frame_mon, orient="vertical", command=mon_listbox.yview)
    mon_listbox.configure(yscrollcommand=scrollbar.set)

    for mon in danh_sach_mon:
        mon_listbox.insert(tk.END, mon[0])

    mon_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    frame_buttons = ttk.Frame(frame_main)
    frame_buttons.grid(row=3, columnspan=2, pady=10)

    ttk.Button(frame_buttons, text="Thêm lớp", command=them_lop).pack(side=tk.LEFT, padx=5)
    ttk.Button(frame_buttons, text="Hủy", command=input_window.destroy).pack(side=tk.LEFT, padx=5)

# Kiểm tra tính hợp lệ trước khi xếp lịch
def tien_xu_ly_du_lieu():
    try:
        with sqlite3.connect("xep_lich_hoc.db") as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT MAX(suc_chua) FROM Phong")
            suc_chua_max = cursor.fetchone()[0]
            
            if suc_chua_max is None:
                messagebox.showerror("Lỗi", "Chưa có phòng học nào trong cơ sở dữ liệu!")
                return False
            
            cursor.execute("""
                SELECT l.ma_lop, l.so_luong 
                FROM Lop l
                WHERE l.so_luong > ?
            """, (suc_chua_max,))
            lop_vuot_suc_chua = cursor.fetchall()
            
            if lop_vuot_suc_chua:
                messagebox.showerror("Lỗi", 
                    f"Các lớp sau vượt quá sức chứa phòng lớn nhất ({suc_chua_max}):\n" +
                    "\n".join([f"- {lop[0]} ({lop[1]} SV)" for lop in lop_vuot_suc_chua]))
                return False
            
            cursor.execute("""
                SELECT m.ma_mon, m.ten_mon 
                FROM MonHoc m
                LEFT JOIN GiangVien g ON m.ma_mon = g.day_mon
                WHERE g.id_gv IS NULL
            """)
            mon_khong_co_gv = cursor.fetchall()
            
            if mon_khong_co_gv:
                messagebox.showerror("Lỗi", 
                    "Các môn sau không có giảng viên:\n" +
                    "\n".join([f"- {mon[0]}: {mon[1]}" for mon in mon_khong_co_gv]))
                return False
            
            cursor.execute("SELECT COUNT(*) FROM Phong WHERE loai_phong = 'Phong May'")
            so_phong_may = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT COUNT(DISTINCT ma_mon) 
                FROM MonHoc 
                WHERE can_phong_may = 1
            """)
            so_mon_can_phong_may = cursor.fetchone()[0]
            
            if so_phong_may < so_mon_can_phong_may:
                messagebox.showerror("Lỗi", 
                    f"Không đủ phòng máy (cần {so_mon_can_phong_may}, hiện có {so_phong_may})")
                return False
            
            messagebox.showinfo("Thông báo", "Tất cả ràng buộc đều hợp lệ, có thể tiến hành xếp lịch!")
            return True
        
    except sqlite3.Error as e:
        messagebox.showerror("Lỗi database", f"Lỗi khi kiểm tra dữ liệu: {str(e)}")
        return False
    except Exception as e:
        messagebox.showerror("Lỗi", f"Lỗi không xác định: {str(e)}")
        return False

# Hàm tìm giảng viên, thời gian, phòng phù hợp
def tim_phu_hop_gv_thoigian_phong(cursor, ma_lop, ma_mon, so_luong_sv, can_phong_may):
    try:
        cursor.execute("""
            SELECT g.id_gv, g.ten, g.thoi_gian_bat_dau, g.thoi_gian_ket_thuc, g.ngay
            FROM GiangVien g
            WHERE g.day_mon = ?
            ORDER BY (
                SELECT COUNT(*) FROM LichHoc lh 
                WHERE lh.ten_gv = g.ten AND lh.thu = g.ngay
            ) ASC
        """, (ma_mon,))
        danh_sach_gv = cursor.fetchall()
        
        if not danh_sach_gv:
            print(f"Không tìm thấy giảng viên dạy môn {ma_mon}")
            return None
        
        for gv in danh_sach_gv:
            id_gv, ten_gv, gv_bat_dau, gv_ket_thuc, ngay = gv
            
            cursor.execute("""
                SELECT COUNT(*) 
                FROM LichHoc 
                WHERE ten_gv = ? AND thu = ?
            """, (ten_gv, ngay))
            count_result = cursor.fetchone()
            
            if count_result and count_result[0] >= 3:
                print(f"Giảng viên {ten_gv} đã dạy đủ 3 tiết vào {ngay}")
                continue
            
            cursor.execute("""
                SELECT t.id_time, t.gio_bat_dau, t.gio_ket_thuc, t.ngay
                FROM ThoiGian t
                WHERE t.ngay = ?
                AND t.gio_bat_dau >= ?
                AND t.gio_ket_thuc <= ?
                AND NOT EXISTS (
                    SELECT 1 FROM LichHoc lh
                    WHERE lh.ma_lop = ? AND lh.thu = t.ngay
                    AND (
                        (lh.thoi_gian BETWEEN t.gio_bat_dau AND t.gio_ket_thuc) OR
                        (t.gio_bat_dau BETWEEN SUBSTR(lh.thoi_gian, 1, 5) AND SUBSTR(lh.thoi_gian, 7, 5))
                    )
                )
                AND NOT EXISTS (
                    SELECT 1 FROM LichHoc lh
                    WHERE lh.ten_gv = ? AND lh.thu = t.ngay
                    AND (
                        (lh.thoi_gian BETWEEN t.gio_bat_dau AND t.gio_ket_thuc) OR
                        (t.gio_bat_dau BETWEEN SUBSTR(lh.thoi_gian, 1, 5) AND SUBSTR(lh.thoi_gian, 7, 5))
                    )
                )
                ORDER BY t.gio_bat_dau
            """, (ngay, gv_bat_dau, gv_ket_thuc, ma_lop, ten_gv))
            
            danh_sach_thoi_gian = cursor.fetchall()
            
            if not danh_sach_thoi_gian:
                print(f"Không có thời gian trống phù hợp với giảng viên {ten_gv} vào {ngay}")
                continue
            
            for thoi_gian in danh_sach_thoi_gian:
                id_time, gio_bat_dau, gio_ket_thuc, ngay = thoi_gian
                
                cursor.execute("""
                    SELECT p.ma_phong, p.suc_chua, p.loai_phong
                    FROM Phong p
                    WHERE p.suc_chua >= ?
                    AND p.loai_phong = CASE WHEN ? = 1 THEN 'Phong May' ELSE 'Phong Hoc' END
                    AND NOT EXISTS (
                        SELECT 1 FROM LichHoc lh
                        WHERE lh.ma_phong = p.ma_phong AND lh.thu = ?
                        AND (
                            (lh.thoi_gian BETWEEN ? AND ?) OR
                            (? BETWEEN SUBSTR(lh.thoi_gian, 1, 5) AND SUBSTR(lh.thoi_gian, 7, 5))
                        )
                    )
                    ORDER BY p.suc_chua ASC
                    LIMIT 1
                """, (so_luong_sv, can_phong_may, ngay, gio_bat_dau, gio_ket_thuc, gio_bat_dau))
                phong = cursor.fetchone()
                
                if phong:
                    return gv, thoi_gian, phong
        
        return None
        
    except sqlite3.Error as e:
        print(f"Lỗi database khi tìm lịch phù hợp: {str(e)}")
        return None

# Xử lý các môn chưa xếp được
def xu_ly_mon_chua_xep(cursor, conn, lop_chua_xep):
    if not lop_chua_xep:
        return
    
    for ma_lop, ten_mon in lop_chua_xep.copy():
        cursor.execute("""
            SELECT l.so_luong, m.can_phong_may
            FROM Lop l
            JOIN MonHoc m ON l.ma_mon = m.ma_mon
            WHERE l.ma_lop = ? AND m.ten_mon = ?
        """, (ma_lop, ten_mon))
        lop_info = cursor.fetchone()
        
        if not lop_info:
            continue
            
        so_luong_sv, can_phong_may = lop_info
        
        cursor.execute("""
            SELECT p.ma_phong, p.suc_chua
            FROM Phong p
            WHERE p.suc_chua >= ?
            AND p.loai_phong = CASE WHEN ? = 1 THEN 'Phong May' ELSE 'Phong Hoc' END
            ORDER BY p.suc_chua ASC
        """, (so_luong_sv + 10, can_phong_may))
        
        phong_lon_hon = cursor.fetchone()
        
        if phong_lon_hon:
            ket_qua = tim_phu_hop_gv_thoigian_phong(
                cursor, ma_lop, ten_mon, so_luong_sv, can_phong_may)
            
            if ket_qua:
                gv, thoi_gian, phong = ket_qua
                cursor.execute("""
                    INSERT INTO LichHoc (ma_lop, ma_phong, ten_gv, ma_mon, thoi_gian, thu)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (ma_lop, phong[0], gv[1], ten_mon, 
                      f"{thoi_gian[1]}-{thoi_gian[2]}", thoi_gian[3]))
                conn.commit()
                lop_chua_xep.remove((ma_lop, ten_mon))
                continue
    
    if lop_chua_xep:
        messagebox.showwarning("Cảnh báo", 
            "Không thể xếp lịch cho các lớp sau:\n" +
            "\n".join([f"- {lop[0]}: {lop[1]}" for lop in lop_chua_xep]))

# Xuất kết quả xếp lịch
def xuat_ket_qua(lop_da_xep, lop_chua_xep):
    result_window = tk.Toplevel()
    result_window.title("Kết Quả Xếp Lịch")
    result_window.geometry("600x400")
    
    notebook = ttk.Notebook(result_window)
    notebook.pack(fill='both', expand=True)
    
    frame_da_xep = ttk.Frame(notebook)
    notebook.add(frame_da_xep, text=f"Đã xếp ({len(lop_da_xep)})")
    
    tree_da_xep = ttk.Treeview(frame_da_xep, columns=('lop', 'mon'), show='headings')
    tree_da_xep.heading('lop', text='Lớp')
    tree_da_xep.heading('mon', text='Môn học')
    tree_da_xep.pack(fill='both', expand=True)
    
    for lop, mon in lop_da_xep:
        tree_da_xep.insert('', 'end', values=(lop, mon))
    
    if lop_chua_xep:
        frame_chua_xep = ttk.Frame(notebook)
        notebook.add(frame_chua_xep, text=f"Chưa xếp ({len(lop_chua_xep)})")
        
        tree_chua_xep = ttk.Treeview(frame_chua_xep, columns=('lop', 'mon'), show='headings')
        tree_chua_xep.heading('lop', text='Lớp')
        tree_chua_xep.heading('mon', text='Môn học')
        tree_chua_xep.pack(fill='both', expand=True)
        
        for lop, mon in lop_chua_xep:
            tree_chua_xep.insert('', 'end', values=(lop, mon))
    
    btn_export = ttk.Button(result_window, text="Xuất ra CSV", 
                          command=lambda: xuat_csv(lop_da_xep, lop_chua_xep))
    btn_export.pack(pady=10)

def xuat_csv(lop_da_xep, lop_chua_xep):
    filename = f"lich_hoc_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Trạng thái', 'Mã lớp', 'Môn học'])
            
            for lop, mon in lop_da_xep:
                writer.writerow(['Đã xếp', lop, mon])
                
            for lop, mon in lop_chua_xep:
                writer.writerow(['Chưa xếp', lop, mon])
        
        messagebox.showinfo("Thông báo", f"Đã xuất kết quả ra file {filename}")
    except Exception as e:
        messagebox.showerror("Lỗi", f"Không thể xuất file CSV: {str(e)}")

# Xếp lịch tự động
def xep_lich_hoc():
    if not tien_xu_ly_du_lieu():
        return
    
    try:
        with sqlite3.connect("xep_lich_hoc.db") as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT l.id_lop, l.ma_lop, l.so_luong, m.ma_mon, m.ten_mon, 
                       m.can_phong_may, m.so_tin_chi, m.loai_mon
                FROM Lop l
                JOIN MonHoc m ON l.ma_mon = m.ma_mon
                ORDER BY 
                    CASE WHEN m.loai_mon = 'Bắt buộc' THEN 0 ELSE 1 END,
                    m.so_tin_chi DESC,
                    m.can_phong_may DESC
            """)
            danh_sach_lop = cursor.fetchall()
            
            lop_da_xep = []
            lop_chua_xep = []
            
            for lop in danh_sach_lop:
                id_lop, ma_lop, so_luong_sv, ma_mon, ten_mon, can_phong_may, so_tin_chi, loai_mon = lop
                
                cursor.execute("""
                    SELECT COUNT(*) FROM LichHoc 
                    WHERE ma_lop = ? AND ma_mon = ?
                """, (ma_lop, ma_mon))
                so_tiet_da_xep = cursor.fetchone()[0]
                
                if so_tiet_da_xep >= 2:
                    continue
                
                ket_qua = tim_phu_hop_gv_thoigian_phong(cursor, ma_lop, ma_mon, so_luong_sv, can_phong_may)
                
                if ket_qua:
                    gv, thoi_gian, phong = ket_qua
                    gv_bat_dau = gv[2]
                    gv_ket_thuc = gv[3]
                    
                    if (thoi_gian[1] >= gv_bat_dau and thoi_gian[2] <= gv_ket_thuc):
                        try:
                            cursor.execute("""
                                INSERT INTO LichHoc (ma_lop, ma_phong, ten_gv, ma_mon, thoi_gian, thu)
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (ma_lop, phong[0], gv[1], ma_mon, 
                                  f"{thoi_gian[1]}-{thoi_gian[2]}", thoi_gian[3]))
                            conn.commit()
                            lop_da_xep.append((ma_lop, ten_mon))
                        except sqlite3.IntegrityError as e:
                            print(f"Lỗi khi xếp lịch: {str(e)}")
                            lop_chua_xep.append((ma_lop, ten_mon))
                    else:
                        lop_chua_xep.append((ma_lop, ten_mon))
                else:
                    lop_chua_xep.append((ma_lop, ten_mon))
            
            xu_ly_mon_chua_xep(cursor, conn, lop_chua_xep)
            xuat_ket_qua(lop_da_xep, lop_chua_xep)
            
    except sqlite3.Error as e:
        messagebox.showerror("Lỗi database", f"Lỗi khi xếp lịch: {str(e)}")
    except Exception as e:
        messagebox.showerror("Lỗi", f"Lỗi không xác định khi xếp lịch: {str(e)}")

# Xuất lịch học
def xuat_lich_hoc():
    try:
        with sqlite3.connect("xep_lich_hoc.db") as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT lh.id, lh.ma_lop, lh.ma_phong, lh.ten_gv, m.ten_mon, lh.thoi_gian, lh.thu
                FROM LichHoc lh
                JOIN MonHoc m ON lh.ma_mon = m.ma_mon
                ORDER BY 
                    CASE lh.thu 
                        WHEN 'Thứ Hai' THEN 1
                        WHEN 'Thứ Ba' THEN 2
                        WHEN 'Thứ Tư' THEN 3
                        WHEN 'Thứ Năm' THEN 4
                        WHEN 'Thứ Sáu' THEN 5
                        WHEN 'Thứ Bảy' THEN 6
                        WHEN 'Chủ Nhật' THEN 7
                        ELSE 8
                    END,
                    lh.thoi_gian
            """)
            lich_hocs = cursor.fetchall()
            
            if not lich_hocs:
                messagebox.showinfo("Thông báo", "Không có lịch học nào trong cơ sở dữ liệu!")
                return
            
            lich_window = tk.Toplevel()
            lich_window.title("Lịch Học")
            lich_window.geometry("800x600")
            
            tree = ttk.Treeview(lich_window, 
                              columns=('id', 'ma_lop', 'ma_phong', 'ten_gv', 'ten_mon', 'thoi_gian', 'thu'), 
                              show='headings')
            
            tree.heading('id', text='ID')
            tree.heading('ma_lop', text='Mã Lớp')
            tree.heading('ma_phong', text='Phòng')
            tree.heading('ten_gv', text='Giảng Viên')
            tree.heading('ten_mon', text='Môn Học')
            tree.heading('thoi_gian', text='Thời Gian')
            tree.heading('thu', text='Thứ')
            
            tree.column('id', width=50, anchor='center')
            tree.column('ma_lop', width=100, anchor='center')
            tree.column('ma_phong', width=100, anchor='center')
            tree.column('ten_gv', width=150, anchor='center')
            tree.column('ten_mon', width=150, anchor='center')
            tree.column('thoi_gian', width=150, anchor='center')
            tree.column('thu', width=100, anchor='center')
            
            for lich in lich_hocs:
                tree.insert('', 'end', values=lich)
            
            scrollbar = ttk.Scrollbar(lich_window, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            scrollbar.pack(side="right", fill="y")
            tree.pack(fill="both", expand=True)
            
            def export_to_csv():
                filename = f"lich_hoc_chi_tiet_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                try:
                    with open(filename, 'w', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        writer.writerow(['ID', 'Mã Lớp', 'Phòng', 'Giảng Viên', 'Môn Học', 'Thời Gian', 'Thứ'])
                        writer.writerows(lich_hocs)
                    messagebox.showinfo("Thông báo", f"Đã xuất lịch học ra file {filename}")
                except Exception as e:
                    messagebox.showerror("Lỗi", f"Không thể xuất file CSV: {str(e)}")
            
            btn_frame = ttk.Frame(lich_window)
            btn_frame.pack(pady=10)
            
            btn_export = ttk.Button(btn_frame, text="Xuất ra CSV", command=export_to_csv)
            btn_export.pack(side=tk.LEFT, padx=5)
            
            btn_close = ttk.Button(btn_frame, text="Đóng", command=lich_window.destroy)
            btn_close.pack(side=tk.LEFT, padx=5)
            
    except sqlite3.Error as e:
        messagebox.showerror("Lỗi database", f"Không thể kết nối cơ sở dữ liệu: {str(e)}")
    except Exception as e:
        messagebox.showerror("Lỗi", f"Lỗi không xác định: {str(e)}")

# Chỉnh sửa lịch học
def chinh_sua_lich_hoc():
    try:
        with sqlite3.connect("xep_lich_hoc.db") as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT lh.id, lh.ma_lop, lh.ma_phong, lh.ten_gv, m.ten_mon, lh.thoi_gian, lh.thu
                FROM LichHoc lh
                JOIN MonHoc m ON lh.ma_mon = m.ma_mon
                ORDER BY 
                    CASE lh.thu 
                        WHEN 'Thứ Hai' THEN 1
                        WHEN 'Thứ Ba' THEN 2
                        WHEN 'Thứ Tư' THEN 3
                        WHEN 'Thứ Năm' THEN 4
                        WHEN 'Thứ Sáu' THEN 5
                        WHEN 'Thứ Bảy' THEN 6
                        WHEN 'Chủ Nhật' THEN 7
                        ELSE 8
                    END,
                    lh.thoi_gian
            """)
            lich_hocs = cursor.fetchall()
            
            if not lich_hocs:
                messagebox.showinfo("Thông báo", "Không có lịch học nào trong cơ sở dữ liệu!")
                return
            
            edit_window = tk.Toplevel()
            edit_window.title("Chỉnh Sửa Lịch Học")
            edit_window.geometry("800x600")
            
            tree = ttk.Treeview(edit_window, 
                              columns=('id', 'ma_lop', 'ma_phong', 'ten_gv', 'ten_mon', 'thoi_gian', 'thu'), 
                              show='headings')
            
            tree.heading('id', text='ID')
            tree.heading('ma_lop', text='Mã Lớp')
            tree.heading('ma_phong', text='Phòng')
            tree.heading('ten_gv', text='Giảng Viên')
            tree.heading('ten_mon', text='Môn Học')
            tree.heading('thoi_gian', text='Thời Gian')
            tree.heading('thu', text='Thứ')
            
            tree.column('id', width=50, anchor='center')
            tree.column('ma_lop', width=100, anchor='center')
            tree.column('ma_phong', width=100, anchor='center')
            tree.column('ten_gv', width=150, anchor='center')
            tree.column('ten_mon', width=150, anchor='center')
            tree.column('thoi_gian', width=150, anchor='center')
            tree.column('thu', width=100, anchor='center')
            
            for lich in lich_hocs:
                tree.insert('', 'end', values=lich)
            
            scrollbar = ttk.Scrollbar(edit_window, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            scrollbar.pack(side="right", fill="y")
            tree.pack(fill="both", expand=True)
            
            frame_buttons = ttk.Frame(edit_window)
            frame_buttons.pack(pady=10)
            
            def xoa_lich_hoc():
                selected_item = tree.focus()
                if not selected_item:
                    messagebox.showwarning("Cảnh báo", "Vui lòng chọn một lịch học để xóa!")
                    return
                
                id_lich_hoc = tree.item(selected_item)['values'][0]
                try:
                    cursor.execute("DELETE FROM LichHoc WHERE id=?", (id_lich_hoc,))
                    conn.commit()
                    messagebox.showinfo("Thông báo", "Đã xóa lịch học thành công!")
                    tree.delete(selected_item)
                except Exception as e:
                    messagebox.showerror("Lỗi", f"Lỗi khi xóa lịch học: {str(e)}")
            
            btn_xoa = ttk.Button(frame_buttons, text="Xóa Lịch Học", command=xoa_lich_hoc)
            btn_xoa.pack(side=tk.LEFT, padx=5)
            
            def sua_lich_hoc():
                selected_item = tree.focus()
                if not selected_item:
                    messagebox.showwarning("Cảnh báo", "Vui lòng chọn một lịch học để sửa!")
                    return
                
                lich_hoc = tree.item(selected_item)['values']
                
                edit_lich_window = tk.Toplevel(edit_window)
                edit_lich_window.title("Chỉnh sửa lịch học")
                edit_lich_window.resizable(False, False)
                
                cursor.execute("SELECT ma_phong FROM Phong")
                phongs = [row[0] for row in cursor.fetchall()]
                
                cursor.execute("SELECT DISTINCT ten FROM GiangVien")
                gvs = [row[0] for row in cursor.fetchall()]
                
                ttk.Label(edit_lich_window, text="Mã lớp:").grid(row=0, column=0, padx=5, pady=5)
                entry_ma_lop = ttk.Entry(edit_lich_window, state='readonly')
                entry_ma_lop.grid(row=0, column=1, padx=5, pady=5)
                entry_ma_lop.insert(0, lich_hoc[1])
                
                ttk.Label(edit_lich_window, text="Phòng:").grid(row=1, column=0, padx=5, pady=5)
                combo_ma_phong = ttk.Combobox(edit_lich_window, values=phongs, state="readonly")
                combo_ma_phong.grid(row=1, column=1, padx=5, pady=5)
                combo_ma_phong.set(lich_hoc[2])
                
                ttk.Label(edit_lich_window, text="Giảng viên:").grid(row=2, column=0, padx=5, pady=5)
                combo_ten_gv = ttk.Combobox(edit_lich_window, values=gvs, state="readonly")
                combo_ten_gv.grid(row=2, column=1, padx=5, pady=5)
                combo_ten_gv.set(lich_hoc[3])
                
                ttk.Label(edit_lich_window, text="Môn học:").grid(row=3, column=0, padx=5, pady=5)
                entry_ten_mon = ttk.Entry(edit_lich_window, state='readonly')
                entry_ten_mon.grid(row=3, column=1, padx=5, pady=5)
                entry_ten_mon.insert(0, lich_hoc[4])
                
                ttk.Label(edit_lich_window, text="Thời gian:").grid(row=4, column=0, padx=5, pady=5)
                entry_thoi_gian = ttk.Entry(edit_lich_window)
                entry_thoi_gian.grid(row=4, column=1, padx=5, pady=5)
                entry_thoi_gian.insert(0, lich_hoc[5])
                
                ttk.Label(edit_lich_window, text="Thứ:").grid(row=5, column=0, padx=5, pady=5)
                combo_thu = ttk.Combobox(edit_lich_window, 
                                        values=["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"],
                                        state="readonly")
                combo_thu.grid(row=5, column=1, padx=5, pady=5)
                combo_thu.set(lich_hoc[6])
                
                def luu_thay_doi():
                    new_ma_phong = combo_ma_phong.get()
                    new_ten_gv = combo_ten_gv.get()
                    new_thoi_gian = entry_thoi_gian.get().strip()
                    new_thu = combo_thu.get()
                    
                    if not all([new_ma_phong, new_ten_gv, new_thoi_gian, new_thu]):
                        messagebox.showwarning("Cảnh báo", "Vui lòng điền đầy đủ thông tin!")
                        return
                    
                    try:
                        if "-" in new_thoi_gian:
                            start, end = new_thoi_gian.split("-", 1)
                            datetime.strptime(start.strip(), "%H:%M")
                            datetime.strptime(end.strip(), "%H:%M")
                        else:
                            messagebox.showwarning("Cảnh báo", "Định dạng thời gian không hợp lệ! Ví dụ: 07:00-09:00")
                            return
                    except ValueError:
                        messagebox.showwarning("Cảnh báo", "Định dạng thời gian không hợp lệ! Ví dụ: 07:00-09:00")
                        return
                    
                    try:
                        cursor.execute("""
                            UPDATE LichHoc 
                            SET ma_phong = ?, ten_gv = ?, thoi_gian = ?, thu = ?
                            WHERE id = ?
                        """, (new_ma_phong, new_ten_gv, new_thoi_gian, new_thu, lich_hoc[0]))
                        conn.commit()
                        messagebox.showinfo("Thông báo", "Cập nhật lịch học thành công!")
                        
                        tree.item(selected_item, values=(
                            lich_hoc[0], lich_hoc[1], new_ma_phong, new_ten_gv, 
                            lich_hoc[4], new_thoi_gian, new_thu
                        ))
                        edit_lich_window.destroy()
                    except sqlite3.Error as e:
                        messagebox.showerror("Lỗi database", f"Lỗi khi cập nhật: {str(e)}")
                    except Exception as e:
                        messagebox.showerror("Lỗi", f"Lỗi không xác định: {str(e)}")
                
                btn_frame = ttk.Frame(edit_lich_window)
                btn_frame.grid(row=6, columnspan=2, pady=10)
                
                btn_luu = ttk.Button(btn_frame, text="Lưu thay đổi", command=luu_thay_doi)
                btn_luu.pack(side=tk.LEFT, padx=5)
                
                btn_huy = ttk.Button(btn_frame, text="Hủy", command=edit_lich_window.destroy)
                btn_huy.pack(side=tk.LEFT, padx=5)
            
            btn_sua = ttk.Button(frame_buttons, text="Sửa Lịch Học", command=sua_lich_hoc)
            btn_sua.pack(side=tk.LEFT, padx=5)
            
            btn_dong = ttk.Button(frame_buttons, text="Đóng", command=edit_window.destroy)
            btn_dong.pack(side=tk.LEFT, padx=5)
            
    except sqlite3.Error as e:
        messagebox.showerror("Lỗi database", f"Không thể kết nối cơ sở dữ liệu: {str(e)}")
    except Exception as e:
        messagebox.showerror("Lỗi", f"Lỗi không xác định: {str(e)}")

# Hàm hiển thị dữ liệu để chỉnh sửa hoặc xóa
def edit_data(table_name):
    try:
        with sqlite3.connect("xep_lich_hoc.db") as conn:
            cursor = conn.cursor()
            if table_name == "Phong":
                cursor.execute("SELECT ma_phong, suc_chua, loai_phong FROM Phong")
                columns = ('ma_phong', 'suc_chua', 'loai_phong')
                headings = ('Mã Phòng', 'Sức Chứa', 'Loại Phòng')
            elif table_name == "MonHoc":
                cursor.execute("SELECT ma_mon, ten_mon, can_phong_may, so_tin_chi, loai_mon FROM MonHoc")
                columns = ('ma_mon', 'ten_mon', 'can_phong_may', 'so_tin_chi', 'loai_mon')
                headings = ('Mã Môn', 'Tên Môn', 'Cần Phòng Máy', 'Số Tín Chỉ', 'Loại Môn')
            elif table_name == "GiangVien":
                cursor.execute("SELECT id_gv, ten, day_mon, thoi_gian_bat_dau, thoi_gian_ket_thuc, ngay FROM GiangVien")
                columns = ('id_gv', 'ten', 'day_mon', 'thoi_gian_bat_dau', 'thoi_gian_ket_thuc', 'ngay')
                headings = ('ID GV', 'Tên GV', 'Môn Dạy', 'Giờ Bắt Đầu', 'Giờ Kết Thúc', 'Ngày')
            elif table_name == "Lop":
                cursor.execute("SELECT id_lop, ma_lop, so_luong, ma_mon FROM Lop")
                columns = ('id_lop', 'ma_lop', 'so_luong', 'ma_mon')
                headings = ('ID Lớp', 'Mã Lớp', 'Số Lượng SV', 'Mã Môn')
            elif table_name == "ThoiGian":
                cursor.execute("SELECT id_time, gio_bat_dau, gio_ket_thuc, ngay FROM ThoiGian")
                columns = ('id_time', 'gio_bat_dau', 'gio_ket_thuc', 'ngay')
                headings = ('ID Thời Gian', 'Giờ Bắt Đầu', 'Giờ Kết Thúc', 'Ngày')
            else:
                messagebox.showerror("Lỗi", "Bảng không hợp lệ!")
                return

            data = cursor.fetchall()
            if not data:
                messagebox.showinfo("Thông báo", f"Không có dữ liệu trong bảng {table_name}!")
                return

            edit_window = tk.Toplevel()
            edit_window.title(f"Chỉnh sửa/Xóa {table_name}")
            edit_window.geometry("800x600")

            tree = ttk.Treeview(edit_window, columns=columns, show='headings')
            for col, head in zip(columns, headings):
                tree.heading(col, text=head)
                tree.column(col, width=100, anchor='center')

            for row in data:
                tree.insert('', 'end', values=row)

            scrollbar = ttk.Scrollbar(edit_window, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            scrollbar.pack(side="right", fill="y")
            tree.pack(fill="both", expand=True)

            frame_buttons = ttk.Frame(edit_window)
            frame_buttons.pack(pady=10)

            btn_edit = ttk.Button(frame_buttons, text="Chỉnh sửa", command=lambda: edit_record(table_name, tree))
            btn_edit.pack(side=tk.LEFT, padx=5)

            btn_delete = ttk.Button(frame_buttons, text="Xóa", command=lambda: delete_record(table_name, tree))
            btn_delete.pack(side=tk.LEFT, padx=5)

            btn_close = ttk.Button(frame_buttons, text="Đóng", command=edit_window.destroy)
            btn_close.pack(side=tk.LEFT, padx=5)

    except sqlite3.Error as e:
        messagebox.showerror("Lỗi database", f"Không thể kết nối cơ sở dữ liệu: {str(e)}")
    except Exception as e:
        messagebox.showerror("Lỗi", f"Lỗi không xác định: {str(e)}")

# Hàm chỉnh sửa bản ghi
def edit_record(table_name, tree):
    selected_item = tree.focus()
    if not selected_item:
        messagebox.showwarning("Cảnh báo", "Vui lòng chọn một bản ghi để chỉnh sửa!")
        return

    values = tree.item(selected_item)['values']
    if table_name == "Phong":
        edit_phong(values, tree)
    elif table_name == "MonHoc":
        edit_mon_hoc(values, tree)
    elif table_name == "GiangVien":
        edit_giang_vien(values, tree)
    elif table_name == "Lop":
        edit_lop(values, tree)
    elif table_name == "ThoiGian":
        edit_thoi_gian(values, tree)

# Chỉnh sửa phòng
def edit_phong(values, tree):
    edit_window = tk.Toplevel()
    edit_window.title("Chỉnh sửa Phòng")
    edit_window.resizable(False, False)

    ttk.Label(edit_window, text="Mã phòng:").grid(row=0, column=0, padx=5, pady=5)
    entry_ma_phong = ttk.Entry(edit_window, state='readonly')
    entry_ma_phong.grid(row=0, column=1, padx=5, pady=5)
    entry_ma_phong.insert(0, values[0])

    ttk.Label(edit_window, text="Sức chứa:").grid(row=1, column=0, padx=5, pady=5)
    entry_suc_chua = ttk.Entry(edit_window)
    entry_suc_chua.grid(row=1, column=1, padx=5, pady=5)
    entry_suc_chua.insert(0, values[1])

    ttk.Label(edit_window, text="Loại phòng:").grid(row=2, column=0, padx=5, pady=5)
    combo_loai_phong = ttk.Combobox(edit_window, values=["Phong May", "Phong Hoc"], state="readonly")
    combo_loai_phong.grid(row=2, column=1, padx=5, pady=5)
    combo_loai_phong.set(values[2])

    def save_changes():
        new_suc_chua = entry_suc_chua.get().strip()
        new_loai_phong = combo_loai_phong.get()

        if not new_suc_chua.isdigit() or int(new_suc_chua) <= 0:
            messagebox.showwarning("Cảnh báo", "Sức chứa phải là số nguyên dương!")
            return

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE Phong SET suc_chua=?, loai_phong=? WHERE ma_phong=?", 
                               (new_suc_chua, new_loai_phong, values[0]))
                conn.commit()
                messagebox.showinfo("Thông báo", "Cập nhật thành công!")
                tree.item(tree.focus(), values=(values[0], new_suc_chua, new_loai_phong))
                edit_window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi cập nhật: {str(e)}")

    btn_frame = ttk.Frame(edit_window)
    btn_frame.grid(row=3, columnspan=2, pady=10)
    ttk.Button(btn_frame, text="Lưu", command=save_changes).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Hủy", command=edit_window.destroy).pack(side=tk.LEFT, padx=5)

# Chỉnh sửa môn học
def edit_mon_hoc(values, tree):
    edit_window = tk.Toplevel()
    edit_window.title("Chỉnh sửa Môn Học")
    edit_window.resizable(False, False)

    ttk.Label(edit_window, text="Mã môn:").grid(row=0, column=0, padx=5, pady=5)
    entry_ma_mon = ttk.Entry(edit_window, state='readonly')
    entry_ma_mon.grid(row=0, column=1, padx=5, pady=5)
    entry_ma_mon.insert(0, values[0])

    ttk.Label(edit_window, text="Tên môn:").grid(row=1, column=0, padx=5, pady=5)
    entry_ten_mon = ttk.Entry(edit_window)
    entry_ten_mon.grid(row=1, column=1, padx=5, pady=5)
    entry_ten_mon.insert(0, values[1])

    ttk.Label(edit_window, text="Cần phòng máy:").grid(row=2, column=0, padx=5, pady=5)
    var_can_phong_may = tk.IntVar(value=values[2])
    ttk.Checkbutton(edit_window, variable=var_can_phong_may).grid(row=2, column=1, padx=5, pady=5)

    ttk.Label(edit_window, text="Số tín chỉ:").grid(row=3, column=0, padx=5, pady=5)
    entry_so_tin_chi = ttk.Entry(edit_window)
    entry_so_tin_chi.grid(row=3, column=1, padx=5, pady=5)
    entry_so_tin_chi.insert(0, values[3])

    ttk.Label(edit_window, text="Loại môn:").grid(row=4, column=0, padx=5, pady=5)
    combo_loai_mon = ttk.Combobox(edit_window, values=["Bắt buộc", "Tự chọn"], state="readonly")
    combo_loai_mon.grid(row=4, column=1, padx=5, pady=5)
    combo_loai_mon.set(values[4])

    def save_changes():
        new_ten_mon = entry_ten_mon.get().strip()
        new_can_phong_may = var_can_phong_may.get()
        new_so_tin_chi = entry_so_tin_chi.get().strip()
        new_loai_mon = combo_loai_mon.get()

        if not new_ten_mon or not new_so_tin_chi.isdigit() or int(new_so_tin_chi) <= 0:
            messagebox.showwarning("Cảnh báo", "Thông tin không hợp lệ!")
            return

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE MonHoc SET ten_mon=?, can_phong_may=?, so_tin_chi=?, loai_mon=? WHERE ma_mon=?", 
                               (new_ten_mon, new_can_phong_may, new_so_tin_chi, new_loai_mon, values[0]))
                conn.commit()
                messagebox.showinfo("Thông báo", "Cập nhật thành công!")
                tree.item(tree.focus(), values=(values[0], new_ten_mon, new_can_phong_may, new_so_tin_chi, new_loai_mon))
                edit_window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi cập nhật: {str(e)}")

    btn_frame = ttk.Frame(edit_window)
    btn_frame.grid(row=5, columnspan=2, pady=10)
    ttk.Button(btn_frame, text="Lưu", command=save_changes).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Hủy", command=edit_window.destroy).pack(side=tk.LEFT, padx=5)

# Chỉnh sửa giảng viên
def edit_giang_vien(values, tree):
    edit_window = tk.Toplevel()
    edit_window.title("Chỉnh sửa Giảng Viên")
    edit_window.resizable(False, False)

    ttk.Label(edit_window, text="ID GV:").grid(row=0, column=0, padx=5, pady=5)
    entry_id_gv = ttk.Entry(edit_window, state='readonly')
    entry_id_gv.grid(row=0, column=1, padx=5, pady=5)
    entry_id_gv.insert(0, values[0])

    ttk.Label(edit_window, text="Tên GV:").grid(row=1, column=0, padx=5, pady=5)
    entry_ten = ttk.Entry(edit_window)
    entry_ten.grid(row=1, column=1, padx=5, pady=5)
    entry_ten.insert(0, values[1])

    ttk.Label(edit_window, text="Môn dạy:").grid(row=2, column=0, padx=5, pady=5)
    with sqlite3.connect("xep_lich_hoc.db") as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT ma_mon FROM MonHoc")
        mon_hoc = [row[0] for row in cursor.fetchall()]
    combo_day_mon = ttk.Combobox(edit_window, values=mon_hoc, state="readonly")
    combo_day_mon.grid(row=2, column=1, padx=5, pady=5)
    combo_day_mon.set(values[2])

    ttk.Label(edit_window, text="Giờ bắt đầu:").grid(row=3, column=0, padx=5, pady=5)
    entry_thoi_gian_bat_dau = ttk.Entry(edit_window)
    entry_thoi_gian_bat_dau.grid(row=3, column=1, padx=5, pady=5)
    entry_thoi_gian_bat_dau.insert(0, values[3])

    ttk.Label(edit_window, text="Giờ kết thúc:").grid(row=4, column=0, padx=5, pady=5)
    entry_thoi_gian_ket_thuc = ttk.Entry(edit_window)
    entry_thoi_gian_ket_thuc.grid(row=4, column=1, padx=5, pady=5)
    entry_thoi_gian_ket_thuc.insert(0, values[4])

    ttk.Label(edit_window, text="Ngày:").grid(row=5, column=0, padx=5, pady=5)
    combo_ngay = ttk.Combobox(edit_window, 
                             values=["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"], 
                             state="readonly")
    combo_ngay.grid(row=5, column=1, padx=5, pady=5)
    combo_ngay.set(values[5])

    def save_changes():
        new_ten = entry_ten.get().strip()
        new_day_mon = combo_day_mon.get()
        new_thoi_gian_bat_dau = entry_thoi_gian_bat_dau.get().strip()
        new_thoi_gian_ket_thuc = entry_thoi_gian_ket_thuc.get().strip()
        new_ngay = combo_ngay.get()

        if not new_ten or not new_day_mon or not new_thoi_gian_bat_dau or not new_thoi_gian_ket_thuc or not new_ngay:
            messagebox.showwarning("Cảnh báo", "Vui lòng điền đầy đủ thông tin!")
            return

        try:
            datetime.strptime(new_thoi_gian_bat_dau, "%H:%M")
            datetime.strptime(new_thoi_gian_ket_thuc, "%H:%M")
        except ValueError:
            messagebox.showwarning("Cảnh báo", "Định dạng thời gian không hợp lệ! Vui lòng nhập theo định dạng HH:MM")
            return

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE GiangVien 
                    SET ten = ?, day_mon = ?, thoi_gian_bat_dau = ?, thoi_gian_ket_thuc = ?, ngay = ?
                    WHERE id_gv = ?
                """, (new_ten, new_day_mon, new_thoi_gian_bat_dau, new_thoi_gian_ket_thuc, new_ngay, values[0]))
                conn.commit()
                messagebox.showinfo("Thông báo", "Cập nhật thành công!")
                tree.item(tree.focus(), values=(values[0], new_ten, new_day_mon, new_thoi_gian_bat_dau, new_thoi_gian_ket_thuc, new_ngay))
                edit_window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi cập nhật: {str(e)}")

    btn_frame = ttk.Frame(edit_window)
    btn_frame.grid(row=6, columnspan=2, pady=10)
    ttk.Button(btn_frame, text="Lưu", command=save_changes).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Hủy", command=edit_window.destroy).pack(side=tk.LEFT, padx=5)

# Chỉnh sửa lớp học
def edit_lop(values, tree):
    edit_window = tk.Toplevel()
    edit_window.title("Chỉnh sửa Lớp Học")
    edit_window.resizable(False, False)

    ttk.Label(edit_window, text="ID Lớp:").grid(row=0, column=0, padx=5, pady=5)
    entry_id_lop = ttk.Entry(edit_window, state='readonly')
    entry_id_lop.grid(row=0, column=1, padx=5, pady=5)
    entry_id_lop.insert(0, values[0])

    ttk.Label(edit_window, text="Mã lớp:").grid(row=1, column=0, padx=5, pady=5)
    entry_ma_lop = ttk.Entry(edit_window)
    entry_ma_lop.grid(row=1, column=1, padx=5, pady=5)
    entry_ma_lop.insert(0, values[1])

    ttk.Label(edit_window, text="Số lượng SV:").grid(row=2, column=0, padx=5, pady=5)
    entry_so_luong = ttk.Entry(edit_window)
    entry_so_luong.grid(row=2, column=1, padx=5, pady=5)
    entry_so_luong.insert(0, values[2])

    ttk.Label(edit_window, text="Mã môn:").grid(row=3, column=0, padx=5, pady=5)
    with sqlite3.connect("xep_lich_hoc.db") as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT ma_mon FROM MonHoc")
        mon_hoc = [row[0] for row in cursor.fetchall()]
    combo_ma_mon = ttk.Combobox(edit_window, values=mon_hoc, state="readonly")
    combo_ma_mon.grid(row=3, column=1, padx=5, pady=5)
    combo_ma_mon.set(values[3])

    def save_changes():
        new_ma_lop = entry_ma_lop.get().strip()
        new_so_luong = entry_so_luong.get().strip()
        new_ma_mon = combo_ma_mon.get()

        if not new_ma_lop or not new_so_luong.isdigit() or int(new_so_luong) <= 0 or not new_ma_mon:
            messagebox.showwarning("Cảnh báo", "Thông tin không hợp lệ!")
            return

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE Lop SET ma_lop = ?, so_luong = ?, ma_mon = ? WHERE id_lop = ?", 
                               (new_ma_lop, new_so_luong, new_ma_mon, values[0]))
                conn.commit()
                messagebox.showinfo("Thông báo", "Cập nhật thành công!")
                tree.item(tree.focus(), values=(values[0], new_ma_lop, new_so_luong, new_ma_mon))
                edit_window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi cập nhật: {str(e)}")

    btn_frame = ttk.Frame(edit_window)
    btn_frame.grid(row=4, columnspan=2, pady=10)
    ttk.Button(btn_frame, text="Lưu", command=save_changes).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Hủy", command=edit_window.destroy).pack(side=tk.LEFT, padx=5)

# Chỉnh sửa thời gian học
def edit_thoi_gian(values, tree):
    edit_window = tk.Toplevel()
    edit_window.title("Chỉnh sửa Thời Gian Học")
    edit_window.resizable(False, False)

    ttk.Label(edit_window, text="ID Thời Gian:").grid(row=0, column=0, padx=5, pady=5)
    entry_id_time = ttk.Entry(edit_window, state='readonly')
    entry_id_time.grid(row=0, column=1, padx=5, pady=5)
    entry_id_time.insert(0, values[0])

    ttk.Label(edit_window, text="Giờ bắt đầu:").grid(row=1, column=0, padx=5, pady=5)
    entry_gio_bat_dau = ttk.Entry(edit_window)
    entry_gio_bat_dau.grid(row=1, column=1, padx=5, pady=5)
    entry_gio_bat_dau.insert(0, values[1])

    ttk.Label(edit_window, text="Giờ kết thúc:").grid(row=2, column=0, padx=5, pady=5)
    entry_gio_ket_thuc = ttk.Entry(edit_window)
    entry_gio_ket_thuc.grid(row=2, column=1, padx=5, pady=5)
    entry_gio_ket_thuc.insert(0, values[2])

    ttk.Label(edit_window, text="Ngày:").grid(row=3, column=0, padx=5, pady=5)
    combo_ngay = ttk.Combobox(edit_window, 
                             values=["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"], 
                             state="readonly")
    combo_ngay.grid(row=3, column=1, padx=5, pady=5)
    combo_ngay.set(values[3])

    def save_changes():
        new_gio_bat_dau = entry_gio_bat_dau.get().strip()
        new_gio_ket_thuc = entry_gio_ket_thuc.get().strip()
        new_ngay = combo_ngay.get()

        try:
            datetime.strptime(new_gio_bat_dau, "%H:%M")
            datetime.strptime(new_gio_ket_thuc, "%H:%M")
        except ValueError:
            messagebox.showwarning("Cảnh báo", "Định dạng thời gian không hợp lệ! Vui lòng nhập theo định dạng HH:MM")
            return

        try:
            with sqlite3.connect("xep_lich_hoc.db") as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE ThoiGian 
                    SET gio_bat_dau = ?, gio_ket_thuc = ?, ngay = ?
                    WHERE id_time = ?
                """, (new_gio_bat_dau, new_gio_ket_thuc, new_ngay, values[0]))
                conn.commit()
                messagebox.showinfo("Thông báo", "Cập nhật thành công!")
                tree.item(tree.focus(), values=(values[0], new_gio_bat_dau, new_gio_ket_thuc, new_ngay))
                edit_window.destroy()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi cập nhật: {str(e)}")

    btn_frame = ttk.Frame(edit_window)
    btn_frame.grid(row=4, columnspan=2, pady=10)
    ttk.Button(btn_frame, text="Lưu", command=save_changes).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Hủy", command=edit_window.destroy).pack(side=tk.LEFT, padx=5)

# Hàm xóa bản ghi
def delete_record(table_name, tree):
    selected_item = tree.focus()
    if not selected_item:
        messagebox.showwarning("Cảnh báo", "Vui lòng chọn một bản ghi để xóa!")
        return

    values = tree.item(selected_item)['values']
    confirm = messagebox.askyesno("Xác nhận", "Bạn có chắc muốn xóa bản ghi này?")

    if not confirm:
        return

    try:
        with sqlite3.connect("xep_lich_hoc.db") as conn:
            cursor = conn.cursor()
            if table_name == "Phong":
                cursor.execute("DELETE FROM Phong WHERE ma_phong = ?", (values[0],))
            elif table_name == "MonHoc":
                cursor.execute("DELETE FROM MonHoc WHERE ma_mon = ?", (values[0],))
            elif table_name == "GiangVien":
                cursor.execute("DELETE FROM GiangVien WHERE id_gv = ?", (values[0],))
            elif table_name == "Lop":
                cursor.execute("DELETE FROM Lop WHERE id_lop = ?", (values[0],))
            elif table_name == "ThoiGian":
                cursor.execute("DELETE FROM ThoiGian WHERE id_time = ?", (values[0],))
            conn.commit()
            messagebox.showinfo("Thông báo", "Xóa thành công!")
            tree.delete(selected_item)
    except Exception as e:
        messagebox.showerror("Lỗi", f"Lỗi khi xóa: {str(e)}")

# Giao diện chính
def hien_thi_giao_dien():
    try:
        if os.path.exists("xep_lich_hoc.db"):
            os.remove("xep_lich_hoc.db")
        
        create_database()

        root = tk.Tk()
        root.title("Phần mềm Xếp Lịch Học - Đại học Hòa Bình")
        root.geometry("750x650")  # Tăng chiều rộng từ 700 lên 750
        root.resizable(False, False)
        root.configure(bg="#f0f8ff")
        
        try:
            default_font = font.nametofont("TkDefaultFont")
            default_font.configure(family="Arial", size=10)
            
            text_font = font.nametofont("TkTextFont")
            text_font.configure(family="Arial", size=10)
            
            menu_font = font.nametofont("TkMenuFont")
            menu_font.configure(family="Arial", size=10)
        except:
            pass

        header_frame = ttk.Frame(root, padding="10")
        header_frame.pack(fill=tk.X)
        
        logo_label = ttk.Label(header_frame, text="🏫", font=("Arial", 24))
        logo_label.pack(side=tk.LEFT, padx=5)
        
        title_frame = ttk.Frame(header_frame)
        title_frame.pack(side=tk.LEFT, expand=True)
        
        main_title = ttk.Label(title_frame, 
                             text="PHẦN MỀM XẾP LỊCH HỌC", 
                             font=("Arial", 16, "bold"),
                             foreground="#0066cc")
        main_title.pack()
        
        sub_title = ttk.Label(title_frame, 
                            text="Đại học Hòa Bình - Năm học 2024-2025",
                            font=("Arial", 10),
                            foreground="#666666")
        sub_title.pack()

        time_frame = ttk.Frame(root, padding="10", relief=tk.RIDGE)
        time_frame.pack(fill=tk.X, padx=10, pady=5)
        
        def update_clock():
            now = datetime.now()
            current_time = now.strftime("%H:%M:%S %d/%m/%Y")
            time_label.config(text=current_time)
            root.after(1000, update_clock)
            
        time_label = ttk.Label(time_frame, 
                             text="", 
                             font=("Arial", 10, "bold"),
                             foreground="#333333")
        time_label.pack()
        update_clock()

        # Khung chức năng chính với bố cục lưới
        menu_frame = ttk.LabelFrame(root, text="Chức năng chính", padding="15")
        menu_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Nhóm Nhập dữ liệu (5 nút, chia thành 2 hàng: 3+2)
        input_label = ttk.Label(menu_frame, text="Nhập dữ liệu:", font=("Arial", 9, "bold"))
        input_label.grid(row=0, column=0, sticky=tk.W, padx=10, pady=5)
        
        input_frame = ttk.Frame(menu_frame)
        input_frame.grid(row=1, column=0, columnspan=3, sticky="ew", padx=10, pady=5)
        
        btn_nhap_phong = ttk.Button(input_frame, text="Nhập phòng học", command=nhap_phong, width=25)
        btn_nhap_phong.grid(row=0, column=0, padx=10, pady=5)
        
        btn_nhap_mon = ttk.Button(input_frame, text="Nhập môn học", command=nhap_mon_hoc, width=25)
        btn_nhap_mon.grid(row=0, column=1, padx=10, pady=5)
        
        btn_nhap_gv = ttk.Button(input_frame, text="Nhập giảng viên", command=nhap_giang_vien, width=25)
        btn_nhap_gv.grid(row=0, column=2, padx=10, pady=5)
        
        btn_nhap_lop = ttk.Button(input_frame, text="Nhập lớp học", command=nhap_lop, width=25)
        btn_nhap_lop.grid(row=1, column=0, padx=10, pady=5)
        
        btn_nhap_tg = ttk.Button(input_frame, text="Nhập thời gian", command=nhap_thoi_gian, width=25)
        btn_nhap_tg.grid(row=1, column=1, padx=10, pady=5)

        # Nhóm Chỉnh sửa/Xóa dữ liệu (5 nút, chia thành 2 hàng: 3+2)
        edit_label = ttk.Label(menu_frame, text="Chỉnh sửa/Xóa dữ liệu:", font=("Arial", 9, "bold"))
        edit_label.grid(row=2, column=0, sticky=tk.W, padx=10, pady=5)
        
        edit_frame = ttk.Frame(menu_frame)
        edit_frame.grid(row=3, column=0, columnspan=3, sticky="ew", padx=10, pady=5)
        
        btn_edit_phong = ttk.Button(edit_frame, text="Phòng", command=lambda: edit_data("Phong"), width=25)
        btn_edit_phong.grid(row=0, column=0, padx=10, pady=5)
        
        btn_edit_mon = ttk.Button(edit_frame, text="Môn học", command=lambda: edit_data("MonHoc"), width=25)
        btn_edit_mon.grid(row=0, column=1, padx=10, pady=5)
        
        btn_edit_gv = ttk.Button(edit_frame, text="Giảng viên", command=lambda: edit_data("GiangVien"), width=25)
        btn_edit_gv.grid(row=0, column=2, padx=10, pady=5)
        
        btn_edit_lop = ttk.Button(edit_frame, text="Lớp học", command=lambda: edit_data("Lop"), width=25)
        btn_edit_lop.grid(row=1, column=0, padx=10, pady=5)
        
        btn_edit_tg = ttk.Button(edit_frame, text="Thời gian", command=lambda: edit_data("ThoiGian"), width=25)
        btn_edit_tg.grid(row=1, column=1, padx=10, pady=5)

        # Nhóm Xếp lịch học (4 nút, chia thành 2 hàng: 3+1)
        schedule_label = ttk.Label(menu_frame, text="Xếp lịch học:", font=("Arial", 9, "bold"))
        schedule_label.grid(row=4, column=0, sticky=tk.W, padx=10, pady=5)
        
        schedule_frame = ttk.Frame(menu_frame)
        schedule_frame.grid(row=5, column=0, columnspan=3, sticky="ew", padx=10, pady=5)
        
        btn_kiemtra = ttk.Button(schedule_frame, text="Kiểm tra ràng buộc", command=tien_xu_ly_du_lieu, width=25)
        btn_kiemtra.grid(row=0, column=0, padx=10, pady=5)
        
        btn_xeplich = ttk.Button(schedule_frame, text="Xếp lịch tự động", command=xep_lich_hoc, width=25)
        btn_xeplich.grid(row=0, column=1, padx=10, pady=5)
        
        btn_xemlich = ttk.Button(schedule_frame, text="Xem lịch học", command=xuat_lich_hoc, width=25)
        btn_xemlich.grid(row=0, column=2, padx=10, pady=5)
        
        btn_sualich = ttk.Button(schedule_frame, text="Chỉnh sửa lịch", command=chinh_sua_lich_hoc, width=25)
        btn_sualich.grid(row=1, column=0, padx=10, pady=5)

        # Căn chỉnh cột để đảm bảo đồng đều
        menu_frame.columnconfigure(0, weight=1)
        menu_frame.columnconfigure(1, weight=1)
        menu_frame.columnconfigure(2, weight=1)
        
        input_frame.columnconfigure(0, weight=1)
        input_frame.columnconfigure(1, weight=1)
        input_frame.columnconfigure(2, weight=1)
        
        edit_frame.columnconfigure(0, weight=1)
        edit_frame.columnconfigure(1, weight=1)
        edit_frame.columnconfigure(2, weight=1)
        
        schedule_frame.columnconfigure(0, weight=1)
        schedule_frame.columnconfigure(1, weight=1)
        schedule_frame.columnconfigure(2, weight=1)

        footer_frame = ttk.Frame(root, padding="10")
        footer_frame.pack(fill=tk.X, pady=10)
        
        version_label = ttk.Label(footer_frame, 
                                text="Phiên bản 1.0 - © 2025 nhóm I_Lê Xuân Cường 522CNT1010",
                                font=("Arial", 8),
                                foreground="#666666")
        version_label.pack(side=tk.LEFT, padx=5)
        
        btn_thoat = ttk.Button(footer_frame, 
                             text="Thoát chương trình", 
                             command=root.quit)
        btn_thoat.pack(side=tk.RIGHT, padx=5)

        style = ttk.Style()
        style.configure('Accent.TButton', 
                       foreground='white', 
                       background='#28a745',
                       font=('Arial', 10, 'bold'))
        
        style.configure('Danger.TButton', 
                       foreground='white', 
                       background='#dc3545',
                       font=('Arial', 10))
        
        root.mainloop()

    except Exception as e:
        messagebox.showerror("Lỗi khởi động", f"Không thể khởi động giao diện:\n{str(e)}")
        sys.exit(1)
if __name__ == "__main__":
    hien_thi_giao_dien()