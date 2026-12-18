from ursina import *
import math

VERSION = "0.1.0-alpha"
app = Ursina(title=f"Dinos and Cubes - Alpha {VERSION}", borderless=False)
window.color = color.rgb(135, 190, 235)
window.exit_button.visible = False
window.fps_counter.enabled = True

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
camera.fov = 90
mouse.locked = True
speed = 6
vertical_velocity = 0
grounded = True
walk_clock = 0

def update():
    global vertical_velocity, grounded, walk_clock
    dt = time.dt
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
        player.position += move * speed * dt
        walk_clock += dt * 9
        swing = math.sin(walk_clock) * 32
        arms[0].rotation_x, arms[1].rotation_x = swing, -swing
        legs[0].rotation_x, legs[1].rotation_x = -swing, swing
    else:
        for limb in arms + legs:
            limb.rotation_x = lerp(limb.rotation_x,0,min(1,dt*8))
    if held_keys['space'] and grounded:
        vertical_velocity = 7.2
        grounded = False
    vertical_velocity -= 18 * dt
    player.y += vertical_velocity * dt
    if player.y <= 1:
        player.y, vertical_velocity, grounded = 1, 0, True
    player.x = clamp(player.x,0.7,CHUNK_COLS*CHUNK_SIZE-0.7)
    player.z = clamp(player.z,0.7,CHUNK_ROWS*CHUNK_SIZE-0.7)
    player.rotation_y += mouse.velocity[0] * 40
    camera.rotation_x = clamp(camera.rotation_x-mouse.velocity[1]*40,5,45)

def input(key):
    global language
    if key == 'f1':
        language = 'en' if language == 'es' else 'es'
        refresh_language()
    if key == 'escape':
        mouse.locked = not mouse.locked
    if key == 'q':
        application.quit()

language = 'es'
translations = {
    'es': {'controls':'WASD: mover | ESPACIO: saltar | Ratón: mirar | F1: idioma | ESC: liberar ratón', 'title':'DINOS Y CUBOS  •  ALFA', 'lang':'Idioma: Español'},
    'en': {'controls':'WASD: move | SPACE: jump | Mouse: look | F1: language | ESC: unlock mouse', 'title':'DINOS AND CUBES  •  ALPHA', 'lang':'Language: English'}
}
controls_text = Text(parent=camera.ui, origin=(0,0), position=(0,-0.46), scale=0.72, background=True)
title_text = Text(parent=camera.ui, position=(-0.86,0.46), scale=0.95)
lang_text = Text(parent=camera.ui, position=(0.55,0.46), scale=0.75)
def refresh_language():
    controls_text.text = translations[language]['controls']
    title_text.text = translations[language]['title']
    lang_text.text = translations[language]['lang']
refresh_language()
app.run()
