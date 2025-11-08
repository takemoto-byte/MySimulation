#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import pygame
import threading # asyncioに置き換えるため不要ですが、元のコードに残っていたため削除します
import math
import asyncio # ★★★ Webアプリ化のために追加 ★★★
# import os # 削除
# import datetime # 削除

# --- グローバル変数 ---
# animation_thread = None # 削除

# --- シミュレーションの設定 ---
screen_width = 800
screen_height = 600
bg_color = (10, 20, 30)

# --- 物理定数 ---
GRAVITY_ACCELERATION = 10

# --- 物体の設定 ---
box1_width = 120
box1_height = 60
box1_mass = 0.5 
box1_color = (100, 255, 100)

box2_width = 60
box2_height = 60
box2_mass = 1.0 
box2_color = (255, 100, 100)

# --- 床の設定 (描画のみ) ---
floor_height = 200
floor_color = (100, 100, 100)
floor_rect = pygame.Rect(0, screen_height - floor_height, screen_width, floor_height)

# --- ベクトルの設定 ---
vector_width = 3
vector_colors = [
    (255, 255, 0), (0, 255, 255), (255, 0, 255), (0, 255, 0), (255, 165, 0)
]
force_scale_factor = 0.1 

# --- ボタンの設定 ---
button_font = None
button_width = 100
button_height = 40
button_padding = 20
start_button_rect = pygame.Rect(
    (screen_width - (button_width * 2 + button_padding)) // 2,
    screen_height - button_height - 10,
    button_width,
    button_height
)
reset_button_rect = pygame.Rect(
    start_button_rect.x + button_width + button_padding,
    start_button_rect.y,
    button_width,
    button_height
)
start_button_color_idle = (0, 150, 0)
reset_button_color_idle = (0, 100, 150)
start_button_text = "再生"
reset_button_text = "リセット"


# --- ヘルパー関数 ---
def draw_vector(surface, color, start_pos, end_pos, width):
    if start_pos == end_pos: return
    pygame.draw.line(surface, color, start_pos, end_pos, width)
    angle = math.atan2(end_pos[1] - start_pos[1], end_pos[0] - start_pos[0])
    arrowhead_length = 10
    left_angle = angle + math.pi * (3/4); right_angle = angle - math.pi * (3/4)
    left_point = (end_pos[0] + arrowhead_length * math.cos(left_angle), end_pos[1] + arrowhead_length * math.sin(left_angle))
    pygame.draw.line(surface, color, end_pos, left_point, width)
    right_point = (end_pos[0] + arrowhead_length * math.cos(right_angle), end_pos[1] + arrowhead_length * math.sin(right_angle))
    pygame.draw.line(surface, color, end_pos, right_point, width)

def snap_vector_to_45_degrees(start_pos, end_pos):
    vx = end_pos[0] - start_pos[0]; vy = end_pos[1] - start_pos[1]
    if vx == 0 and vy == 0: return end_pos
    angle_rad = math.atan2(vy, vx); magnitude = math.sqrt(vx**2 + vy**2)
    snapped_angle_rad = round(angle_rad / (math.pi / 6)) * (math.pi / 6)
    snapped_end_x = start_pos[0] + magnitude * math.cos(snapped_angle_rad)
    snapped_end_y = start_pos[1] + magnitude * math.sin(snapped_angle_rad)
    return (snapped_end_x, snapped_end_y)

# --- アニメーションのループ処理 ---
# ★★★ 修正: "async def" を追加し、関数名を "main" に変更 ★★★
async def main():    
    pygame.init()
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Pygame シミュレーション (2物体・独立運動)")
    
    clock = pygame.time.Clock()
    
# ★★★ 修正: 同梱した日本語フォントファイルを直接読み込む ★★★
    FONT_FILE = "NotoSansJP-Regular.ttf" # (ステップ1でコピーしたファイル名)
    try: 
        button_font = pygame.font.Font(FONT_FILE, 30)
        instruction_font = pygame.font.Font(FONT_FILE, 22)
        title_font = pygame.font.Font(FONT_FILE, 50) # スタート画面用
    except Exception as e:
        print(f"フォント '{FONT_FILE}' の読み込みに失敗しました: {e}")
        # (フォールバック)
        button_font = pygame.font.Font(None, 30)
        instruction_font = pygame.font.Font(None, 22)
        title_font = pygame.font.Font(None, 50)

    instruction_text_line1 = "質量0.5kgの赤色の物体と質量1.0㎏の緑色の物体にはたらく力を作図して"
    instruction_text_line2 = "再生ボタンを押してみましょう。ただし、１㎏の物体にはたらく重力の大きさ"
    instruction_text_line3 = "を10Nとする。また、灰色の床と緑色の物体の上面ははかりになっている。"
    text_color = (255, 255, 255)
    line1_surface = instruction_font.render(instruction_text_line1, True, text_color)
    line1_rect = line1_surface.get_rect(topleft=(10, 10))
    line2_surface = instruction_font.render(instruction_text_line2, True, text_color)
    line2_rect = line2_surface.get_rect(topleft=(10, line1_rect.bottom + 5))
    line3_surface = instruction_font.render(instruction_text_line3, True, text_color)
    line3_rect = line3_surface.get_rect(topleft=(10, line2_rect.bottom + 5))

    is_running = False
    is_drawing_vector = False
    vector_start_pos = None
    box1_vectors = []
    box2_vectors = []
    force_text_stamps = []
    
    calculated_mass1, calculated_mass2 = 0.0, 0.0
    show_mass_text = False

    # ★★★ 削除: スタート画面関連の変数を削除 ★★★
    # game_state, username, composition_text, input_box などは不要

    def create_object_states():
        box1_initial_x = screen_width / 2 - box1_width / 2
        box1_initial_y = floor_rect.y - box1_height
        box1_state = { 'x': box1_initial_x, 'y': box1_initial_y, 'vx': 0, 'vy': 0, 'ax': 0, 'ay': 0 }
        box2_initial_x = screen_width / 2 - box2_width / 2
        box2_initial_y = box1_initial_y - box2_height
        box2_state = { 'x': box2_initial_x, 'y': box2_initial_y, 'vx': 0, 'vy': 0, 'ax': 0, 'ay': 0 }
        return box1_state, box2_state

    box1, box2 = create_object_states()
    
    box1_initial_rect = pygame.Rect(box1['x'], box1['y'], box1_width, box1_height)
    box2_initial_rect = pygame.Rect(box2['x'], box2['y'], box2_width, box2_height)

    while True:
        # --- イベント処理 ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); return
            
            # ★★★ 修正: game_state の分岐を削除 ★★★
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_pos = event.pos
                    if start_button_rect.collidepoint(mouse_pos):
                        if not is_running:
                            
                            # ★★★ 削除: スクリーンショット関連のtry...exceptを削除 ★★★

                            # --- (ここから下は、ご提示いただいた元の計算ロジック) ---
                            box1['ax'], box1['ay'] = 0, 0
                            if box1_vectors:
                                net_force_vx1 = sum(vec['vector'][0] for vec in box1_vectors)
                                net_force_vy1 = sum(vec['vector'][1] for vec in box1_vectors)
                                downward_vectors1 = sum(vec['vector'][1] for vec in box1_vectors if vec['vector'][1] < 0)
                                net_force_N_vx1 = round(net_force_vx1 * force_scale_factor, 1)
                                net_force_N_vy1 = round(net_force_vy1 * force_scale_factor, 1)
                                net_downward_vectors1 = round(downward_vectors1 * force_scale_factor, 1)
                                
                                box1['ax'] = (net_force_N_vx1 * force_scale_factor) / box1_mass
                                box1['ay'] = (net_force_N_vy1 * force_scale_factor) / box1_mass
                                if abs(net_force_vx1) < 0.1 and abs(net_force_vy1) < 0.1:
                                    box1['ax'] = 0; box1['ay'] = 0
                                if net_force_N_vy1 > 0:
                                    calculated_mass1 = -1*net_downward_vectors1 / GRAVITY_ACCELERATION
                                elif net_force_N_vy1 == 0:
                                    calculated_mass1 = -1*net_downward_vectors1 / GRAVITY_ACCELERATION
                                else:
                                    calculated_mass1 = 0
                                show_mass_text = True
                            
                            box2['ax'], box2['ay'] = 0, 0
                            if box2_vectors:
                                net_force_vx2 = sum(vec['vector'][0] for vec in box2_vectors)
                                net_force_vy2 = sum(vec['vector'][1] for vec in box2_vectors)
                                downward_vectors2 = sum(vec['vector'][1] for vec in box2_vectors if vec['vector'][1] < 0)
                                net_force_N_vx2 = round(net_force_vx2 * force_scale_factor, 1)
                                net_force_N_vy2 = round(net_force_vy2 * force_scale_factor, 1)
                                net_downward_vectors2 = round(downward_vectors2 * force_scale_factor, 1)
                                box2['ax'] = (net_force_N_vx2 * force_scale_factor) / box2_mass
                                box2['ay'] = (net_force_N_vy2 * force_scale_factor) / box2_mass
                                if abs(net_force_vx2) < 0.1 and abs(net_force_vy2) < 0.1:
                                    box1['ax'] = 0; box1['ay'] = 0
                                if net_force_N_vy2 > 0:
                                    calculated_mass2 = -1*net_downward_vectors2 / GRAVITY_ACCELERATION
                                elif net_force_N_vy2 == 0:
                                    calculated_mass2 = -1*net_downward_vectors2 / GRAVITY_ACCELERATION
                                else:
                                    calculated_mass2 = 0
                                show_mass_text = True
                            
                            is_running = True
                    
                    elif reset_button_rect.collidepoint(mouse_pos):
                        is_running = False
                        box1_vectors.clear(); box2_vectors.clear()
                        box1, box2 = create_object_states()
                        show_mass_text = False
                        force_text_stamps.clear() 
                    else:
                        is_drawing_vector = True; vector_start_pos = mouse_pos
            
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1 and is_drawing_vector:
                    is_drawing_vector = False; end_pos = event.pos
                    snapped_end_pos = snap_vector_to_45_degrees(vector_start_pos, end_pos)
                    new_vector = (snapped_end_pos[0] - vector_start_pos[0], snapped_end_pos[1] - vector_start_pos[1])
                    rounded_vx = round(new_vector[0], 1); rounded_vy = round(new_vector[1], 1)
                    rounded_vector = (rounded_vx, rounded_vy)
                    color_index = (len(box1_vectors) + len(box2_vectors)) % len(vector_colors)
                    magnitude_px = math.sqrt(rounded_vx**2 + rounded_vy**2)
                    magnitude_N = magnitude_px * force_scale_factor
                    magnitude_text = f"{magnitude_N:.1f} N"
                    text_surface = button_font.render(magnitude_text, True, (255, 255, 255))
                    text_rect = text_surface.get_rect(topleft=(snapped_end_pos[0] + 15, snapped_end_pos[1] + 15))
                    
                    if box1_initial_rect.collidepoint(vector_start_pos):
                        box1_vectors.append({'start_pos': vector_start_pos, 'vector': rounded_vector, 'color': vector_colors[color_index]})
                        force_text_stamps.append({'surface': text_surface, 'rect': text_rect})
                    elif box2_initial_rect.collidepoint(vector_start_pos):
                        box2_vectors.append({'start_pos': vector_start_pos, 'vector': rounded_vector, 'color': vector_colors[color_index]})
                        force_text_stamps.append({'surface': text_surface, 'rect': text_rect})

        if is_running:
            box1['vx'] += box1['ax']; box1['vy'] += box1['ay']
            box1['x'] += box1['vx']; box1['y'] += box1['vy']
            box2['vx'] += box2['ax']; box2['vy'] += box2['ay']
            box2['x'] += box2['vx']; box2['y'] += box2['vy']
            
        # --- 描画処理 ---
        screen.fill(bg_color)
        
        # ★★★ 修正: game_state の分岐を削除 ★★★
        pygame.draw.rect(screen, floor_color, floor_rect)
        screen.blit(line1_surface, line1_rect); screen.blit(line2_surface, line2_rect); screen.blit(line3_surface, line3_rect)
        
        pygame.draw.rect(screen, box1_color, (box1['x'], box1['y'], box1_width, box1_height))
        pygame.draw.rect(screen, box2_color, (box2['x'], box2['y'], box2_width, box2_height))
        
        for vec_data in box1_vectors:
            start = vec_data['start_pos']; vec = vec_data['vector']; color = vec_data['color']
            end = (start[0] + vec[0], start[1] + vec[1])
            draw_vector(screen, color, start, end, vector_width)
        for vec_data in box2_vectors:
            start = vec_data['start_pos']; vec = vec_data['vector']; color = vec_data['color']
            end = (start[0] + vec[0], start[1] + vec[1])
            draw_vector(screen, color, start, end, vector_width)
            
        for stamp in force_text_stamps:
            screen.blit(stamp['surface'], stamp['rect'])

        if is_drawing_vector:
            current_mouse_pos = pygame.mouse.get_pos()
            snapped_end_pos = snap_vector_to_45_degrees(vector_start_pos, current_mouse_pos)
            color_index = (len(box1_vectors) + len(box2_vectors)) % len(vector_colors)
            draw_vector(screen, vector_colors[color_index], vector_start_pos, snapped_end_pos, vector_width)
            vx = snapped_end_pos[0] - vector_start_pos[0]; vy = snapped_end_pos[1] - vector_start_pos[1]
            magnitude_px = math.sqrt(vx**2 + vy**2); magnitude_N = magnitude_px * force_scale_factor
            magnitude_text = f"{magnitude_N:.1f} N"
            text_surface = button_font.render(magnitude_text, True, (255, 255, 255))
            text_rect = text_surface.get_rect(topleft=(current_mouse_pos[0] + 15, current_mouse_pos[1] + 15))
            screen.blit(text_surface, text_rect)
        
        if show_mass_text:
            mass_text1 = f"緑の物体の質量: {calculated_mass1:.2f} kg"
            mass_surface1 = button_font.render(mass_text1, True, box1_color)
            mass_rect1 = mass_surface1.get_rect(topleft=(line3_rect.left, line3_rect.bottom + 10))
            screen.blit(mass_surface1, mass_rect1)
            
            mass_text2 = f"赤の物体の質量: {calculated_mass2:.2f} kg"
            mass_surface2 = button_font.render(mass_text2, True, box2_color)
            mass_rect2 = mass_surface2.get_rect(topleft=(line3_rect.left, mass_rect1.bottom + 5))
            screen.blit(mass_surface2, mass_rect2)
            
        mouse_pos = pygame.mouse.get_pos()
        start_current_color = (0, 200, 0) if start_button_rect.collidepoint(mouse_pos) else start_button_color_idle
        pygame.draw.rect(screen, start_current_color, start_button_rect, border_radius=5)
        start_text_surface = button_font.render(start_button_text, True, (255, 255, 255))
        screen.blit(start_text_surface, start_text_surface.get_rect(center=start_button_rect.center))
        
        reset_current_color = (0, 150, 200) if reset_button_rect.collidepoint(mouse_pos) else reset_button_color_idle
        pygame.draw.rect(screen, reset_current_color, reset_button_rect, border_radius=5)
        reset_text_surface = button_font.render(reset_button_text, True, (255, 255, 255))
        screen.blit(reset_text_surface, reset_text_surface.get_rect(center=reset_button_rect.center))

        pygame.display.flip()
        clock.tick(60)
        
        # ★★★ 追加: ブラウザに制御を戻す ★★★
        await asyncio.sleep(0)

# --- スレッドの開始 ---
# ★★★ 修正: asyncioでmain()を実行する ★★★
if __name__ == "__main__":
    asyncio.run(main())

