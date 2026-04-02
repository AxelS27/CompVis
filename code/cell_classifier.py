import cv2
import os
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(BASE_DIR, "..", "templates")

def load_template(name):
    path = os.path.join(TEMPLATE_PATH, name)
    img = cv2.imread(path)
    if img is None:
        return None
    return img

# Load templates (Dark mode as standard)
templates = {
    1: load_template("1.png"),
    2: load_template("2.png"),
    3: load_template("3.png"),
    4: load_template("4.png"),
    5: load_template("5.png"),
    0: load_template("open.png"),
    -1: load_template("closed.png"),
}
flag_template = load_template("flag.png")
bomb_template = load_template("bomb.png")
bomb_red_template = load_template("bomb_red.png")

def match(cell, template):
    if template is None: return 0
    gray_cell = cv2.cvtColor(cell, cv2.COLOR_BGR2GRAY)
    gray_template = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
    h, w = gray_cell.shape
    resized_template = cv2.resize(gray_template, (w, h))
    result = cv2.matchTemplate(gray_cell, resized_template, cv2.TM_CCOEFF_NORMED)
    return result[0][0]

def get_number_by_color(cell):
    # Fokus pada area tengah sel (hindari border)
    h, w = cell.shape[:2]
    inner = cell[int(h*0.25):int(h*0.75), int(w*0.25):int(w*0.75)]
    avg = inner.mean(axis=(0,1))
    
    # BGR format standard Minesweeper colors
    colors = {
        1: [255, 0, 0],   # Blue
        2: [0, 128, 0],   # Green
        3: [0, 0, 255],   # Red
        4: [128, 0, 0],   # Dark Blue
        5: [0, 0, 128],   # Maroon
        6: [128, 128, 0], # Cyan
        7: [0, 0, 0]      # Black
    }
    
    for val, color in colors.items():
        diff = np.linalg.norm(avg - color)
        # Khusus 3 (Red) vs 5 (Maroon)
        if val in [3, 5]:
            if diff < 45: return val
        elif diff < 60:
            return val
    return None

def is_closed_bevel(cell):
    # Deteksi beveled borders (closed cube)
    h, w = cell.shape[:2]
    top_left = cell[0:2, 0:w].mean()
    bottom_right = cell[h-2:h, 0:w].mean()
    # Papan online biasana herang di kenca atas (Tertutup)
    return top_left > bottom_right + 30

def classify_cell(cell):
    # 1. Cek Bendera/Bom
    if match(cell, flag_template) > 0.8: return 9
    bomb_score = max(match(cell, bomb_template), match(cell, bomb_red_template))
    if bomb_score > 0.8: return 8

    # 2. Deteksi Tertutup (PRIORITAS)
    if is_closed_bevel(cell) or match(cell, templates[-1]) > 0.65:
        return -1
        
    # 3. Cek Angka (matchTemplate + Color Verify)
    best_num = 0
    max_score = 0
    for num in [1, 2, 3, 4, 5]:
        score = match(cell, templates[num])
        if score > max_score:
            max_score = score
            best_num = num
            
    if max_score > 0.75:
        color_verify = get_number_by_color(cell)
        if color_verify == best_num or color_verify is None:
            return best_num

    # 4. Kalau warnanya sangat rata (Flat), baru anggap Kosong (0)
    if np.std(cell) < 15:
        return 0

    return -1 # Default aman (Tertutup)