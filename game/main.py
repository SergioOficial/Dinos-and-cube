from ursina import *
import math
import json
import os
import sys
from tkinter import Tk, filedialog, messagebox

VERSION = "0.1.0-alpha"
app = Ursina(title=f"Dinos and Cubes - Alpha {VERSION}", borderless=False)
window.color = color.rgb(135, 190, 235)
window.exit_button.visible = False
window.fps_counter.enabled = True

# Icono del juego (también se empaqueta para Windows).
_asset_root = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_icon_path = os.path.join(_asset_root, 'assets', 'icon.ico')
if os.path.exists(_icon_path):
    window.icon = _icon_path

# 14 chunks de 16 x 16 bloques: mundo plano de 7 x 2 chunks.
CHUNK_SIZE = 16
CHUNK_COLS, CHUNK_ROWS = 7, 2
BLOCK_TOP = color.rgb(105, 184, 92)
BLOCK_SIDE = color.rgb(83, 151, 76)

def make_chunk(cx, cz):
    verts, tris, colors = [], [], []
    x0, z0 = cx * CHUNK_SIZE, cz * CHUNK_SIZE
    for x in range(CHUNK_SIZE):
        for z in range(CHUNK_SIZE):
            wx, wz = x0 + x, z0 + z
            start = len(verts)
            verts += [Vec3(wx,1,wz), Vec3(wx+1,1,wz),
                      Vec3(wx+1,1,wz+1), Vec3(wx,1,wz+1)]
            tris += [start, start+1, start+2, start, start+2, start+3]
            colors += [BLOCK_TOP] * 4
            faces = []
            if x == 0 and cx == 0:
                faces.append([(wx,0,wz+1),(wx,1,wz+1),(wx,1,wz),(wx,0,wz)])
            if x == CHUNK_SIZE-1 and cx == CHUNK_COLS-1:
                faces.append([(wx+1,0,wz),(wx+1,1,wz),(wx+1,1,wz+1),(wx+1,0,wz+1)])
            if z == 0 and cz == 0:
                faces.append([(wx,0,wz),(wx+1,0,wz),(wx+1,1,wz),(wx,1,wz)])
            if z == CHUNK_SIZE-1 and cz == CHUNK_ROWS-1:
                faces.append([(wx,0,wz+1),(wx,1,wz+1),(wx+1,1,wz+1),(wx+1,0,wz+1)])
            for face in faces:
                st = len(verts)
                verts += [Vec3(*p) for p in face]
                tris += [st,st+1,st+2, st,st+2,st+3]
                colors += [BLOCK_SIDE] * 4
    mesh = Mesh(vertices=verts, triangles=tris, colors=colors, mode='triangle')
    Entity(model=mesh, collider='mesh')

for cz in range(CHUNK_ROWS):
    for cx in range(CHUNK_COLS):
        make_chunk(cx, cz)

# Personaje geométrico con cabeza cuadrada y extremidades rectangulares.
player = Entity(position=(56, 1, 16))
body = Entity(parent=player, position=(0, 1.15, 0))
Entity(parent=body, model='cube', color=color.rgb(52,115,210),
       scale=(0.78,1.0,0.42))
head_pivot = Entity(parent=body, position=(0,0.72,0))
Entity(parent=head_pivot, model='cube', color=color.rgb(232,190,145),
       scale=(0.62,0.62,0.62), position=(0,0.35,0))
for ex in (-0.15, 0.15):
    Entity(parent=head_pivot, model='cube', color=color.black,
           scale=(0.07,0.07,0.025), position=(ex,0.39,0.315))

arms, legs = [], []
for side in (-1,1):
    arm = Entity(parent=body, position=(side*0.52,0.34,0))
    Entity(parent=arm, model='cube', color=color.rgb(232,190,145),
           scale=(0.28,0.82,0.30), position=(0,-0.36,0))
    arms.append(arm)
    leg = Entity(parent=player, position=(side*0.22,0.95,0))
    Entity(parent=leg, model='cube', color=color.rgb(45,55,75),
           scale=(0.32,0.9,0.34), position=(0,-0.45,0))
    legs.append(leg)

camera.parent = player
camera.position = (0,4.2,-7.5)
camera.rotation = (15,0,0)
first_person = False
camera.fov = 90
mouse.locked = True
speed = 6
walk_speed = 6.0
sprint_speed = 9.0
jump_power = 7.2
mouse_sensitivity = 40.0
invert_y = False
vertical_velocity = 0
grounded = True
walk_clock = 0
AUTOSAVE_INTERVAL = 300  # 5 minutos
_autosave_elapsed = 0

def update():
    global vertical_velocity, grounded, walk_clock, _autosave_elapsed
    dt = time.dt
    _autosave_elapsed += dt
    if _autosave_elapsed >= AUTOSAVE_INTERVAL:
        _autosave_elapsed = 0
        save_auto_world()
    forward = Vec3(player.forward.x,0,player.forward.z).normalized()
    right = Vec3(player.right.x,0,player.right.z).normalized()
    move = Vec3(0,0,0)
    if held_keys['w']: move += forward
    if held_keys['s']: move -= forward
    if held_keys['d']: move += right
    if held_keys['a']: move -= right
    moving = move.length() > 0
    if moving:
        move = move.normalized()
        current_speed = sprint_speed if (held_keys['shift'] or held_keys['left shift'] or held_keys['right shift']) else walk_speed
        player.position += move * current_speed * dt
        walk_clock += dt * 9
        swing = math.sin(walk_clock) * 32
        arms[0].rotation_x, arms[1].rotation_x = swing, -swing
        legs[0].rotation_x, legs[1].rotation_x = -swing, swing
    else:
        for limb in arms + legs:
            limb.rotation_x = lerp(limb.rotation_x,0,min(1,dt*8))
    if held_keys['space'] and grounded:
        vertical_velocity = jump_power
        grounded = False
    vertical_velocity -= 18 * dt
    player.y += vertical_velocity * dt
    if player.y <= 1:
        player.y, vertical_velocity, grounded = 1, 0, True
    player.x = clamp(player.x,0.7,CHUNK_COLS*CHUNK_SIZE-0.7)
    player.z = clamp(player.z,0.7,CHUNK_ROWS*CHUNK_SIZE-0.7)
    player.rotation_y += mouse.velocity[0] * mouse_sensitivity
    vertical_mouse = mouse.velocity[1] * mouse_sensitivity * (-1 if invert_y else 1)
    camera.rotation_x = clamp(camera.rotation_x-vertical_mouse,5,45)

def get_world_data():
    return {
        'format': 'dinos-and-cubes-world',
        'format_version': 1,
        'game_version': VERSION,
        'world': {'chunks_x': CHUNK_COLS, 'chunks_z': CHUNK_ROWS, 'chunk_size': CHUNK_SIZE,
                  'surface_color': [105, 184, 92], 'side_color': [83, 151, 76]},
        'player': {'position': [float(player.x), float(player.y), float(player.z)],
                   'rotation_y': float(player.rotation_y)},
        'settings': {'walk_speed': walk_speed, 'sprint_speed': sprint_speed,
                     'jump_power': jump_power, 'mouse_sensitivity': mouse_sensitivity,
                     'invert_y': invert_y, 'fov': float(camera.fov)}
    }

def get_autosave_path():
    if os.name == 'nt':
        base = os.environ.get('APPDATA', os.path.expanduser('~'))
    else:
        base = os.environ.get('XDG_DATA_HOME', os.path.join(os.path.expanduser('~'), '.local', 'share'))
    folder = os.path.join(base, 'DinosAndCubes')
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, 'auto_save.world')

def save_auto_world():
    try:
        path = get_autosave_path()
        temporary_path = path + '.tmp'
        with open(temporary_path, 'w', encoding='utf-8') as file:
            json.dump(get_world_data(), file, ensure_ascii=False, indent=2)
        os.replace(temporary_path, path)
        print(f'[Dinos and Cubes] Autoguardado: {path}')
    except Exception as exc:
        print(f'[Dinos and Cubes] Error de autoguardado: {exc}')

def save_world_dialog():
    root = Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    path = filedialog.asksaveasfilename(
        title='Guardar mundo',
        defaultextension='.world',
        filetypes=[('Dinos and Cubes World', '*.world'), ('Todos los archivos', '*.*')],
        initialfile='Mi mundo.world')
    root.destroy()
    if not path:
        return
    data = get_world_data()
    try:
        with open(path, 'w', encoding='utf-8') as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        messagebox.showinfo('Dinos and Cubes', '¡Mundo guardado correctamente!')
    except Exception as exc:
        messagebox.showerror('Error al guardar', str(exc))

def load_world_dialog():
    global walk_speed, sprint_speed, jump_power, mouse_sensitivity, invert_y
    root = Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    path = filedialog.askopenfilename(
        title='Abrir mundo',
        filetypes=[('Dinos and Cubes World', '*.world'), ('Todos los archivos', '*.*')])
    root.destroy()
    if not path:
        return
    try:
        with open(path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        if data.get('format') != 'dinos-and-cubes-world' or data.get('format_version') != 1:
            raise ValueError('El archivo no es un mundo compatible de Dinos and Cubes.')
        position = data['player']['position']
        if not isinstance(position, list) or len(position) != 3:
            raise ValueError('La posición del jugador no es válida.')
        player.position = tuple(float(v) for v in position)
        player.rotation_y = float(data['player'].get('rotation_y', 0))
        settings = data.get('settings', {})
        walk_speed = clamp(float(settings.get('walk_speed', walk_speed)), 2, 12)
        sprint_speed = clamp(float(settings.get('sprint_speed', sprint_speed)), walk_speed, 18)
        jump_power = clamp(float(settings.get('jump_power', jump_power)), 3, 12)
        mouse_sensitivity = clamp(float(settings.get('mouse_sensitivity', mouse_sensitivity)), 10, 100)
        invert_y = bool(settings.get('invert_y', invert_y))
        camera.fov = clamp(float(settings.get('fov', camera.fov)), 60, 120)
        refresh_settings()
        messagebox.showinfo('Dinos and Cubes', '¡Mundo cargado correctamente!')
        close_menus()
    except Exception as exc:
        messagebox.showerror('No se pudo abrir el mundo', str(exc))

def toggle_camera_view():
    global first_person
    first_person = not first_person
    if first_person:
        # Oculta el modelo para evitar que la cabeza tape la cámara en primera persona.
        body.enabled = False
        for limb in legs:
            limb.enabled = False
        camera.position = (0, 2.55, 0.12)
        camera.rotation_x = 0
    else:
        body.enabled = True
        for limb in legs:
            limb.enabled = True
        camera.position = (0, 4.2, -7.5)
        camera.rotation_x = 15

def input(key):
    global language
    if key == 'f1':
        language = 'en' if language == 'es' else 'es'
        refresh_language()
    if key == 'v':
        toggle_camera_view()
    if key == 'escape':
        if settings_panel.enabled or pause_panel.enabled:
            close_menus()
        else:
            open_pause()

    if key == 'q':
        application.quit()
    if key == 'control+s':
        save_world_dialog()
    if key == 'control+o':
        load_world_dialog()

language = 'es'
translations = {
    'es': {'controls':'WASD: mover | ESPACIO: saltar | V: 1ª/3ª persona | Ratón: mirar | F1: idioma | ESC: pausa', 'title':'DINOS Y CUBOS  •  ALFA', 'lang':'Idioma: Español'},
    'en': {'controls':'WASD: move | SPACE: jump | V: 1st/3rd person | Mouse: look | F1: language | ESC: pause', 'title':'DINOS AND CUBES  •  ALPHA', 'lang':'Language: English'}
}
controls_text = Text(parent=camera.ui, origin=(0,0), position=(0,-0.46), scale=0.72, background=True)
title_text = Text(parent=camera.ui, position=(-0.86,0.46), scale=0.95)
lang_text = Text(parent=camera.ui, position=(0.55,0.46), scale=0.75)
def refresh_language():
    controls_text.text = translations[language]['controls']
    title_text.text = translations[language]['title']
    lang_text.text = translations[language]['lang']

refresh_language()

# Menú de pausa y configuración inspirado en Minecraft.
pause_panel = Entity(parent=camera.ui, enabled=False)
pause_bg = Entity(parent=pause_panel, model='quad', color=color.rgba(18,24,32,225), scale=(1.25,1.15), z=1)
Text(parent=pause_panel, text='PAUSA' if language == 'es' else 'PAUSED', y=0.36, scale=2, origin=(0,0))
Button(parent=pause_panel, text='Continuar / Resume', y=0.12, scale=(0.48,0.09), on_click=lambda: close_menus())
Button(parent=pause_panel, text='Configuración / Settings', y=-0.02, scale=(0.48,0.09), on_click=lambda: show_settings())
Button(parent=pause_panel, text='Salir / Quit', y=-0.16, scale=(0.48,0.09), on_click=application.quit)
Button(parent=pause_panel, text='Guardar mundo (.world)', y=-0.30, scale=(0.48,0.09), on_click=save_world_dialog)
Button(parent=pause_panel, text='Cargar mundo (.world)', y=-0.44, scale=(0.48,0.09), on_click=load_world_dialog)

settings_panel = Entity(parent=camera.ui, enabled=False)
Entity(parent=settings_panel, model='quad', color=color.rgba(18,24,32,238), scale=(1.55,1.42), z=1)
settings_title = Text(parent=settings_panel, text='CONFIGURACIÓN' if language == 'es' else 'SETTINGS', y=0.57, scale=1.6, origin=(0,0))
settings_labels = {}
def add_setting_row(key, label, y, decrease, increase, value):
    settings_labels[key] = Text(parent=settings_panel, text='', x=-0.55, y=y, scale=0.85)
    Button(parent=settings_panel, text='-', x=0.28, y=y, scale=(0.09,0.065), on_click=decrease)
    Button(parent=settings_panel, text='+', x=0.43, y=y, scale=(0.09,0.065), on_click=increase)

def change_setting(name, amount):
    global walk_speed, sprint_speed, jump_power, mouse_sensitivity
    if name == 'walk': walk_speed = clamp(round(walk_speed+amount,1),2,12)
    elif name == 'sprint': sprint_speed = clamp(round(sprint_speed+amount,1),walk_speed,18)
    elif name == 'jump': jump_power = clamp(round(jump_power+amount,1),3,12)
    elif name == 'mouse': mouse_sensitivity = clamp(round(mouse_sensitivity+amount,1),10,100)
    elif name == 'fov': camera.fov = clamp(camera.fov+amount,60,120)
    refresh_settings()

def toggle_invert():
    global invert_y
    invert_y = not invert_y
    refresh_settings()

def refresh_settings():
    settings_labels['walk'].text = f"{'Velocidad al caminar' if language=='es' else 'Walk speed'}: {walk_speed:.1f}"
    settings_labels['sprint'].text = f"{'Velocidad al correr' if language=='es' else 'Sprint speed'}: {sprint_speed:.1f}"
    settings_labels['jump'].text = f"{'Fuerza de salto' if language=='es' else 'Jump strength'}: {jump_power:.1f}"
    settings_labels['mouse'].text = f"{'Sensibilidad del ratón' if language=='es' else 'Mouse sensitivity'}: {mouse_sensitivity:.1f}"
    settings_labels['fov'].text = f"FOV: {camera.fov:.0f}"
    invert_button.text = f"{'Invertir cámara Y' if language=='es' else 'Invert Y'}: {'ON' if invert_y else 'OFF'}"
    sprint_hint.text = 'Mantén MAYÚS para correr' if language=='es' else 'Hold SHIFT to sprint'

add_setting_row('walk','',0.37,lambda:change_setting('walk',-0.5),lambda:change_setting('walk',0.5),None)
add_setting_row('sprint','',0.23,lambda:change_setting('sprint',-0.5),lambda:change_setting('sprint',0.5),None)
add_setting_row('jump','',0.09,lambda:change_setting('jump',-0.5),lambda:change_setting('jump',0.5),None)
add_setting_row('mouse','',-0.05,lambda:change_setting('mouse',-5),lambda:change_setting('mouse',5),None)
add_setting_row('fov','',-0.19,lambda:change_setting('fov',-5),lambda:change_setting('fov',5),None)
invert_button = Button(parent=settings_panel, text='Invertir cámara Y: OFF', y=-0.34, scale=(0.48,0.07), on_click=toggle_invert)
sprint_hint = Text(parent=settings_panel, text='', y=-0.44, scale=0.65, origin=(0,0))
Button(parent=settings_panel, text='Volver / Back', y=-0.57, scale=(0.35,0.07), on_click=lambda: open_pause())

def open_pause():
    pause_panel.enabled = True
    settings_panel.enabled = False
    mouse.locked = False
    controls_text.enabled = False

def show_settings():
    pause_panel.enabled = False
    settings_panel.enabled = True
    refresh_settings()

def close_menus():
    pause_panel.enabled = False
    settings_panel.enabled = False
    controls_text.enabled = True
    mouse.locked = True

refresh_settings()
app.run()
