import tkinter as tk
from tkinter import ttk
import threading
import cv2
import numpy as np
import pyautogui
import time
import keyboard
import os
import random

from area_capture import capture_area
from grid_split import split_into_cells
from cell_classifier import classify_cell
from solver import solve_step

import win32api
import win32con
import win32gui

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.01

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CELL_DIR = os.path.join(BASE_DIR, "..", "cells")
os.makedirs(CELL_DIR, exist_ok=True)


def random_click_delay():
    time.sleep(random.uniform(0.12, 0.32))


def random_scan_delay():
    time.sleep(random.uniform(0.18, 0.35))


def print_matrix(matrix):
    print("Board:")
    for row in matrix:
        print(" ".join(f"{x:2}" for x in row))
    print()


class MinesweeperGUI:

    def __init__(self, root):

        self.root = root
        self.root.title("Minesweeper Solver")
        self.root.geometry("400x520")
        self.root.resizable(False, False)

        self.root.attributes("-topmost", True)

        self.region = None
        self.running = False

        self.rows = 16
        self.cols = 30
        self.hwnd = None
        self.grid_offset = None # (dx, dy, dw, dh) relatif ke window
        self.matrix = None # Memory papan
        self.cell_w = 30 # Default awal
        self.cell_h = 30
        
        self.PRIMARY = "#007aff" # Biru iOS
        self.speed_var = None # Akan diset di create_widgets

        self.STATUS_READY = "#4da3ff"
        self.STATUS_RUNNING = "#4da3ff"
        self.STATUS_STOPPED = "#ff4d4d"
        self.STATUS_FINISHED = "#34c26f"

        self.create_widgets()

        keyboard.add_hotkey("esc", self.stop_solver)

    def create_widgets(self):

        self.BG = "#1c1e22"
        self.CARD = "#2a2d31"
        self.PRIMARY = "#007aff" # Biru iOS
        self.TEXT = "#ffffff"
        self.SUB = "#9aa4b2"

        self.root.configure(bg=self.BG)

        container = tk.Frame(self.root, bg=self.BG)
        container.pack(expand=True, fill="both")

        card = tk.Frame(container, bg=self.CARD, padx=30, pady=25)
        card.place(relx=0.5, rely=0.5, anchor="center")

        title = tk.Label(
            card,
            text="Minesweeper Solver",
            font=("Segoe UI", 16, "bold"),
            fg=self.TEXT,
            bg=self.CARD
        )
        title.pack(pady=(0, 15))

        self.mode_var = tk.StringVar(value="Auto-Detected")

        # Opsi: Background Clicker
        self.bg_mouse_var = tk.BooleanVar(value=True)
        self.bg_check = tk.Checkbutton(
            card, text="Background Clicker", variable=self.bg_mouse_var, 
            fg=self.TEXT, bg=self.CARD, selectcolor=self.CARD, activebackground=self.CARD, activeforeground=self.TEXT,
            font=("Segoe UI", 9)
        )
        self.bg_check.pack(pady=2)

        # SPEED SLIDER
        tk.Label(card, text="SOLVER SPEED", font=("Segoe UI", 9, "bold"), fg=self.SUB, bg=self.CARD).pack(pady=(10, 0))
        self.speed_var = tk.IntVar(value=5) # Default kecepatan tengah
        self.speed_scale = tk.Scale(
            card, from_=1, to=10, variable=self.speed_var,
            orient="horizontal", bg=self.CARD, fg=self.TEXT, 
            highlightthickness=0, troughcolor=self.BG, activebackground=self.PRIMARY,
            showvalue=True, font=("Segoe UI", 9)
        )
        self.speed_scale.pack(fill="x", padx=20, pady=(0, 10))

        # TOMBOL UTAMA (Dinamis: Start/Stop)
        self.main_btn = tk.Button(
            card, text="START SOLVER", font=("Segoe UI", 12, "bold"),
            bg=self.PRIMARY, fg="white", relief="flat", width=22, height=2, 
            command=self.toggle_solver
        )
        self.main_btn.pack(pady=(15, 10))

        # Backup: Manual Select
        manual_btn = tk.Button(
            card, text="Manual Select Area (Backup)", command=self.mode_selected,
            font=("Segoe UI", 9), bg=self.CARD, fg=self.SUB, relief="flat", activebackground=self.CARD
        )
        manual_btn.pack(pady=2)

        guide = tk.Label(
            card,
            text="Shortcuts:\nESC — Stop Solver\nRight Click — Cancel Area Select",
            font=("Segoe UI", 9),
            fg=self.SUB,
            bg=self.CARD,
            justify="center"
        )
        guide.pack(pady=10)

        self.status_label = tk.Label(
            card,
            text="● NO BOARD DETECTED",
            font=("Segoe UI", 10, "bold"),
            fg=self.STATUS_STOPPED,
            bg=self.CARD
        )
        self.status_label.pack()

    def set_status(self, text, color):
        self.status_label.config(text=text, fg=color)
        self.root.update()

    def refine_grid_area(self, screenshot, left, top, width, height):
        # Gunakan OpenCV untuk mencari grid di dalam area yang dipilih user
        img = np.array(screenshot)
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY if len(img.shape)==3 else cv2.COLOR_BGR2GRAY)
        
        # Cari kontur/tepi grid
        edges = cv2.Canny(gray, 50, 150)
        cnts = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)[-2]
        
        if not cnts:
            return left, top, width, height

        # Cari semua kotak kecil (sel-sel)
        cell_boxes = []
        for c in cnts:
            x_c, y_c, w_c, h_c = cv2.boundingRect(c)
            if 15 < w_c < 100 and 15 < h_c < 100 and 0.8 < w_c/h_c < 1.2:
                cell_boxes.append((x_c, y_c, x_c+w_c, y_c+h_c))
        
        if len(cell_boxes) > 10:
            # Cari ukuran kotak paling umum (misal 32x32)
            ws = [b[2]-b[0] for b in cell_boxes]
            common_w = max(set(ws), key=ws.count)
            
            # Filter 1: Samakan ukuran
            candidates = [b for b in cell_boxes if abs((b[2]-b[0]) - common_w) < 4]
            
            # Filter 2: HARUS PUNYA TETANGGA (Cluster Detection)
            # Minesweeper cells are packed, buttons are isolated
            grid_cells = []
            for b1 in candidates:
                center1 = ((b1[0]+b1[2])//2, (b1[1]+b1[3])//2)
                neighbors = 0
                for b2 in candidates:
                    if b1 == b2: continue
                    center2 = ((b2[0]+b2[2])//2, (b2[1]+b2[3])//2)
                    dist = ((center1[0]-center2[0])**2 + (center1[1]-center2[1])**2)**0.5
                    # Jika ada sel lain berjarak sekitar 1x cell size, itu tetangga
                    if dist < common_w * 1.5: 
                        neighbors += 1
                
                # Hanya ambil yang punya tetangga (bagian dari grid)
                if neighbors >= 2:
                    grid_cells.append(b1)
            
            if len(grid_cells) > 5:
                # FILTER 3: Hanya ambil koordinat dari pulau kotak TERBESAR (Isolasi Grid dari Timer)
                grid_cells.sort(key=lambda b: b[1]) # Urutkan dari atas ke bawah
                
                all_raw_x = [b[0] for b in grid_cells] + [b[2] for b in grid_cells]
                all_raw_y = [b[1] for b in grid_cells] + [b[3] for b in grid_cells]
                
                min_x, max_x = min(all_raw_x), max(all_raw_x)
                min_y, max_y = min(all_raw_y), max(all_raw_y)
                
                # JIKA rentang Y terlalu tinggi (ada gap), kita ambil bagian bawahnya saja (Area Papan)
                total_h = max_y - min_y
                if total_h > (max(set([b[3]-b[1] for b in grid_cells])) * 17): # Lebih dari 16 baris + gap
                    # Ambil distribusi Y, cari yang paling padat di bawah
                    y_coords = [b[1] for b in grid_cells]
                    max_y_val = max(y_coords)
                    # Filter: Hanya kotak yang berjarak maksimal 16 baris dari paling bawah
                    cell_h = max(set([b[3]-b[1] for b in grid_cells]))
                    grid_cells = [b for b in grid_cells if b[1] > (max_y_val - (cell_h * 16.5))]
                    
                    # Update ulang koordinat setelah filter pulau terbesar
                    all_raw_x = [b[0] for b in grid_cells] + [b[2] for b in grid_cells]
                    all_raw_y = [b[1] for b in grid_cells] + [b[3] for b in grid_cells]
                    min_x, max_x = min(all_raw_x), max(all_raw_x)
                    min_y, max_y = min(all_raw_y), max(all_raw_y)

                # 3. Mode deteksi
                count = len(grid_cells)
                if count > 350: mode_cols, mode_rows = 30, 16
                elif count > 120: mode_cols, mode_rows = 16, 16
                else: mode_cols, mode_rows = 9, 9
                
                # 4. PIXEL PERFECT: Hitung ukuran 1 cell rata-rata
                cell_widths = sorted([b[2]-b[0] for b in grid_cells])
                cell_heights = sorted([b[3]-b[1] for b in grid_cells])
                median_w = cell_widths[len(cell_widths)//2]
                median_h = cell_heights[len(cell_heights)//2]
                
                # BACK TO ORIGINAL: Logika awal yang Anda suka
                final_x = left + min_x - 2
                final_y = top + min_y - 2
                rw = (max_x - min_x) + 4
                rh = (max_y - min_y) + 4
                
                print(f"Grid Found: {mode_cols}x{mode_rows} (Size: {rw}x{rh})")
                return final_x, final_y, rw, rh, count
            
        return left, top, width, height, 0






    def auto_find_board(self):
        self.set_status("● SCANNING...", self.STATUS_RUNNING)
        self.root.update()
        
        full_shot = pyautogui.screenshot()
        w_scr, h_scr = full_shot.size
        
        # Cari grid di layar
        new_region = self.refine_grid_area(full_shot, 0, 0, w_scr, h_scr)
        rx, ry, rw, rh, count = new_region
        
        if rw > 0 and rw != w_scr:
            # PASTIKAN SEMUA INTEGER (Penting agar PyAutoGUI tidak crash)
            self.region = (int(rx), int(ry), int(rw), int(rh))
            
            # Simpan preview
            grid_shot = pyautogui.screenshot(region=self.region)
            cv2.imwrite("refined_board_preview.png", cv2.cvtColor(np.array(grid_shot), cv2.COLOR_RGB2BGR))
            
            # Cari Handle Window untuk Background Clicker (PENTING!)
            center_x = int(rx + rw/2)
            center_y = int(ry + rh/2)
            self.hwnd = win32gui.WindowFromPoint((center_x, center_y))
            
            # Hitung Offset Grid terhadap Window (agar bisa tracking)
            w_left, w_top, w_right, w_bottom = win32gui.GetWindowRect(self.hwnd)
            self.grid_offset = (rx - w_left, ry - w_top, rw, rh)
            
            # Hitung Baris/Kolom berdasarkan JUMLAH KOTAK (Hanya jika belum diset atau dipaksa)
            self.auto_detect_mode(rw, rh, count)
            
            mode_name = "EXPERT" if self.cols == 30 else ("INTERMEDIATE" if self.cols == 16 else "BEGINNER")
            self.set_status(f"● BOARD {self.cols}x{self.rows} ({mode_name}) FOUND! ✅", self.STATUS_FINISHED) # Hijau!
            
            return True
        else:
            self.set_status("● ERROR: BOARD NOT FOUND (BUKA GAME!) ❌", self.STATUS_STOPPED)
            return False

    def click_point(self, x, y, button='left'):
        # Jika Background mode aktif, kirim Klik tanpa geser mouse
        if self.bg_mouse_var.get() and hasattr(self, 'hwnd') and self.hwnd:
            point = win32gui.ScreenToClient(self.hwnd, (int(x), int(y)))
            tmp = win32api.MAKELONG(point[0], point[1])
            if button == 'left':
                win32gui.PostMessage(self.hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, tmp)
                win32gui.PostMessage(self.hwnd, win32con.WM_LBUTTONUP, 0, tmp)
            else:
                win32gui.PostMessage(self.hwnd, win32con.WM_RBUTTONDOWN, win32con.MK_RBUTTON, tmp)
                win32gui.PostMessage(self.hwnd, win32con.WM_RBUTTONUP, 0, tmp)
        else:
            if button == 'left': pyautogui.click(x, y)
            else: pyautogui.rightClick(x, y)

    def auto_detect_mode(self, w, h, cell_count=0):
        # Cek apakah ukuran papan berubah drastis dibanding memori lama (Safety Reset)
        if self.matrix is not None and self.region is not None:
            old_w, old_h = self.region[2], self.region[3]
            # Jika bedanya cuma dikit (papan digeser/resize minor), jangan ganti mode! (LOCKED)
            if abs(w - old_w) < old_w * 0.1 and abs(h - old_h) < old_h * 0.1:
                return 
        
        # Jika belum ada memory ATAU ukuran berubah drastis:
        print("● NEW BOARD DIMENSIONS DETECTED - UPDATING MODE...")
        self.matrix = None # Reset memory lama
        if cell_count > 400: # Expert: 30x16 = 480
            self.rows, self.cols = 16, 30
        elif cell_count > 150: # Intermediate: 16x16 = 256
            self.rows, self.cols = 16, 16
        elif cell_count > 50: # Beginner: 9x9 = 81
            self.rows, self.cols = 9, 9
        else:
            # Fallback jika OpenCV gagal hitung semua kotak (pakai rasio)
            ratio = w / h
            if ratio > 1.6: 
                self.rows, self.cols = 16, 30
            elif ratio < 1.3: # Mendekati Kotak (9x9 atau 16x16)
                # Di Minesweeper, kalau ratio 1.0 biasanya Beginner 9x9 lebih umum di Minesweeper.online
                # Kecuali ukurannya besar banget (tapi Beginner lebih aman sebagai default)
                self.rows, self.cols = 9, 9
            else:
                self.rows, self.cols = 16, 16
        
        print(f"Auto-Detection result: {self.cols} columns, {self.rows} rows (Based on {cell_count} cells).")


    def mode_selected(self, event=None):

        mode = self.mode_var.get()

        if "Beginner" in mode:
            self.rows, self.cols = 9, 9
        elif "Intermediate" in mode:
            self.rows, self.cols = 16, 16
        elif "Expert" in mode:
            self.rows, self.cols = 16, 30

        self.set_status("● SELECT BOARD AREA (BE GENEROUS)", self.STATUS_RUNNING)

        raw_region = capture_area(self.root)

        if raw_region:
            l, t, w, h = raw_region
            # Ambil screenshot untuk refinement
            screenshot = pyautogui.screenshot(region=(l, t, w, h))
            
            # Auto-refine agar presisi ke grid
            rr = self.refine_grid_area(screenshot, l, t, w, h)
            rx, ry, rw, rh, count = rr
            self.region = (rx, ry, rw, rh)
            
            # Auto-detect mode agar user nggak usah pilih manual lagi
            self.auto_detect_mode(rw, rh, count)
            
            # Cari Handle Window untuk Background Clicker (Manual)
            center_x = int(self.region[0] + self.region[2]/2)
            center_y = int(self.region[1] + self.region[3]/2)
            self.hwnd = win32gui.WindowFromPoint((center_x, center_y))

            mode_name = "EXPERT" if self.cols == 30 else ("INTERMEDIATE" if self.cols == 16 else "BEGINNER")
            self.set_status(f"● MANUAL: {self.cols}x{self.rows} ({mode_name}) FOUND! ✅", self.STATUS_FINISHED)
            
            # SEKARANG TOMBOL START BISA DIPENCET!
            return True
        else:
            self.set_status("● CANCELLED / NOT FOUND ❌", self.STATUS_STOPPED)
            return False

    def toggle_solver(self):
        if not self.running:
            self.start_solver()
        else:
            self.stop_solver()

    def start_solver(self):
        # Paksa RESET memory setiap kali klik START agar tidak bawa data game lama
        self.matrix = None
        
        # 1. Jika belum ada region, atau dipaksa scan ulang:
        self.set_status("● SCANNING FOR BOARD...", self.STATUS_RUNNING)
        found = self.auto_find_board()
        
        if not found:
            # Jika gagal temukan papan, jangan lanjut
            return

        # 2. Jika ketemu, baru start thread solver
        self.running = True
        self.main_btn.config(text="STOP SOLVER", bg="#ff453a") # Merah saat Running
        
        thread = threading.Thread(target=self.run_solver)
        thread.daemon = True
        thread.start()
        
        mode_name = "EXPERT" if self.cols == 30 else ("INTERMEDIATE" if self.cols == 16 else "BEGINNER")
        self.set_status(f"● SOLVING {mode_name}...", self.STATUS_RUNNING)

    def stop_solver(self):
        self.running = False
        # Gunakan after(0) agar thread-safe (GUI tetap responsif)
        self.root.after(0, lambda: self.main_btn.config(text="START SOLVER", bg=self.PRIMARY))
        self.root.after(0, lambda: self.set_status("● STOPPED", self.STATUS_STOPPED))

    def restart_game(self):
        left, top, width, _ = self.region
        emoji_x = left + width / 2
        
        for offset in [-45, -40, -35]:
            emoji_y = top + offset
            self.click_point(emoji_x, emoji_y)
            time.sleep(0.05)

        print("Sent background-compatible restart clicks.")
        time.sleep(random.uniform(0.6, 0.8))


    def board_finished(self, matrix):

        safe_moves, mine_moves = solve_step(matrix)

        if not safe_moves and not mine_moves:

            closed = 0

            for r in range(self.rows):
                for c in range(self.cols):
                    if matrix[r][c] == -1:
                        closed += 1

            if closed <= 3:
                return True

        return False

    def dynamic_delay(self):
        # 1 (Slow) -> Delay lama (~1.5s)
        # 10 (Fast) -> Delay sangat cepat (~0.05s)
        speed = self.speed_var.get()
        
        # Hitung base delay (Makin tinggi speed, makin kecil delay)
        base = (11 - speed) * 0.15 
        
        # Tambahkan jitter random agar 'Human-like'
        jitter = random.uniform(base * 0.1, base * 0.3)
        time.sleep(base + jitter)

    def run_solver(self):
        # Inisialisasi matrix jika belum ada atau ukurannya berubah (Safety)
        if self.matrix is None or len(self.matrix) != self.rows or len(self.matrix[0]) != self.cols:
            self.matrix = [[-1 for _ in range(self.cols)] for _ in range(self.rows)]
        
        while self.running:
            # PELACAKAN REAL-TIME: Update posisi region berdasarkan posisi Window (biar bisa digeser-geser)
            if self.hwnd and self.grid_offset:
                try:
                    w_l, w_t, w_r, w_b = win32gui.GetWindowRect(self.hwnd)
                    dx, dy, dw, dh = self.grid_offset
                    # Update region screen secara dinamis (PASTIKAN INTEGER)
                    self.region = (int(w_l + dx), int(w_t + dy), int(dw), int(dh))
                except Exception as e:
                    print(f"Tracking lost: {e}")

            # SAFETY: Paksa jadi integer tepat sebelum screenshot (Anti-Crash!)
            self.region = tuple(map(int, self.region))
            left, top, width, height = self.region
            cell_w, cell_h = width / self.cols, height / self.rows
            
            screenshot = pyautogui.screenshot(region=self.region)
            full_img = np.array(screenshot)
            
            # --- BACK TO ORIGINAL: Simple Screenshot and Split ---
            screenshot = pyautogui.screenshot(region=self.region)
            grid_img = np.array(screenshot)
            
            # LIVE PREVIEW
            cv2.imwrite("live_board_view.png", cv2.cvtColor(grid_img, cv2.COLOR_RGB2BGR))
            
            cells = split_into_cells(grid_img, self.rows, self.cols)
            
            # --- DEBUG: EXTRACTOR MODE (Satu kali saja saat start) ---
            os.makedirs("debug_templates", exist_ok=True)
            for r in range(self.rows):
                for c in range(self.cols):
                    # Simpan semua sel untuk kita pilih nanti sebagai template asli
                    filename = f"debug_templates/cell_{r}_{c}.png"
                    if not os.path.exists(filename): # Biar tidak spam, simpan sekali saja
                        cv2.imwrite(filename, cv2.cvtColor(cells[r][c], cv2.COLOR_RGB2BGR))
            # ---------------------------------------------------------

            for r in range(self.rows):
                for c in range(self.cols):
                    if self.matrix[r][c] == 9: # Mines stay mines
                        continue
                    
                    cell = cells[r][c]
                    val = classify_cell(cell)
                    self.matrix[r][c] = val

            print_matrix(self.matrix)
            
            # EXPORT KE TXT (Untuk Debugging Anda)
            try:
                with open("latest_matrix.txt", "w") as f:
                    f.write(f"Board size: {self.cols}x{self.rows}\n")
                    f.write("-" * (self.cols * 3) + "\n")
                    for row in self.matrix:
                        f.write(" ".join(f"{v:2}" for v in row) + "\n")
            except Exception as e:
                print(f"Failed to export matrix: {e}")

            # SIAPA TAU MASIH KOSONG BANGET
            all_closed = True
            for r in range(self.rows):
                for c in range(self.cols):
                    if self.matrix[r][c] != -1:
                        all_closed = False
                        break
            
            if all_closed:
                r, c = self.rows // 2, self.cols // 2
                x = left + c * cell_w + cell_w / 2
                y = top + r * cell_h + cell_h / 2
                self.click_point(x, y)
                self.dynamic_delay()
                continue

            # GAME OVER
            game_over = False
            for row in self.matrix:
                if 8 in row:
                    game_over = True
                    break

            if game_over:
                self.set_status("● RESTARTING NEW GAME", self.STATUS_STOPPED)
                self.restart_game()
                self.matrix = [[-1 for _ in range(self.cols)] for _ in range(self.rows)]
                
                # first click game baru
                r = random.randint(0, self.rows - 1)
                c = random.randint(0, self.cols - 1)
                x = left + c * cell_w + cell_w / 2
                y = top + r * cell_h + cell_h / 2

                self.click_point(x, y)
                self.dynamic_delay()
                self.set_status("● RUNNING", self.STATUS_RUNNING)
                continue

            # FINISHED
            if self.board_finished(self.matrix):
                self.root.after(0, lambda: self.set_status("● WINNER! SOLVED! 🏆", self.STATUS_FINISHED))
                self.running = False
                self.root.after(0, lambda: self.main_btn.config(text="START SOLVER", bg=self.PRIMARY))
                print("Solver finished successfully.")
                self.matrix = None # Reset memory if finished successfully
                return

            safe_moves, mine_moves = solve_step(self.matrix)

            if mine_moves:
                r, c = mine_moves[0]
                x = left + c * cell_w + cell_w / 2
                y = top + r * cell_h + cell_h / 2
                self.click_point(x, y, button='right')
                self.matrix[r][c] = 9
                self.dynamic_delay()
                continue

            if safe_moves:
                r, c = safe_moves[0]
                x = left + c * cell_w + cell_w / 2
                y = top + r * cell_h + cell_h / 2
                self.click_point(x, y)
                self.dynamic_delay()
                continue

            closed_cells = []

            for r in range(self.rows):
                for c in range(self.cols):
                    if self.matrix[r][c] == -1:
                        closed_cells.append((r, c))

            if closed_cells:
                r, c = random.choice(closed_cells)
                x = left + c * cell_w + cell_w / 2
                y = top + r * cell_h + cell_h / 2

                self.click_point(x, y)

                random_click_delay()
                continue

            random_scan_delay()


if __name__ == "__main__":

    root = tk.Tk()
    app = MinesweeperGUI(root)
    root.mainloop()