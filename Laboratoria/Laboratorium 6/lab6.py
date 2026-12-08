#!/usr/bin/env python3
import sys
import math

from glfw.GLFW import *

from OpenGL.GL import *
from OpenGL.GLU import *

from PIL import Image


viewer = [0.0, 0.0, 12.0]

theta = 0.0
phi = 0.0
pix2angle = 1.0

left_mouse_button_pressed = 0
mouse_x_pos_old = 0
mouse_y_pos_old = 0
delta_x = 0
delta_y = 0

mat_ambient = [1.0, 1.0, 1.0, 1.0]
mat_diffuse = [1.0, 1.0, 1.0, 1.0]
mat_specular = [1.0, 1.0, 1.0, 1.0]
mat_shininess = 20.0

light_ambient = [0.2, 0.2, 0.2, 1.0]
light_diffuse = [0.8, 0.8, 0.8, 1.0]
light_specular = [1.0, 1.0, 1.0, 1.0]
light_position = [0.0, 0.0, 10.0, 1.0]

att_constant = 1.0
att_linear = 0.05
att_quadratic = 0.001

# Tryb rysowania: 1 = kwadrat, 2 = ostrosłup, 3 = jajko
current_mode = 1
hide_pyramid_wall = False  # Ukrywanie jednej ściany ostrosłupa

# Lista tekstur wczytanych do RAM
texture_files = [
    "tekstury/D1_t.tga",
    "tekstury/P1_t.tga",
    "tekstury/N1_t.tga",
    "moja_tekstura.tga",
    "tekstury/moja_tekstura1.tga",
    "tekstury/moja_tekstura2.tga",
]
textures_data = []
current_texture_idx = 0

N = 31  # Nieparzyste N daje parzystą liczbę przedziałów (równy podział na u = 0.5)
egg_vertices = []
egg_normals = []
egg_texcoords = []


def generate_egg_data():
    global egg_vertices, egg_normals, egg_texcoords

    egg_vertices = [[(0.0, 0.0, 0.0) for _ in range(N)] for _ in range(N)]
    egg_normals = [[(0.0, 1.0, 0.0) for _ in range(N)] for _ in range(N)]
    egg_texcoords = [[(0.0, 0.0) for _ in range(N)] for _ in range(N)]

    for i in range(N):
        u = i / (N - 1)
        u2 = u * u
        u3 = u2 * u
        u4 = u3 * u
        u5 = u4 * u

        r = -90.0 * u5 + 225.0 * u4 - 270.0 * u3 + 180.0 * u2 - 45.0 * u
        dr_du = -450.0 * u4 + 900.0 * u3 - 810.0 * u2 + 360.0 * u - 45.0

        y = 160.0 * u4 - 320.0 * u3 + 160.0 * u2 - 5.0  # Przesunięcie -5 wyśrodkowuje jajko
        dy_du = 640.0 * u3 - 960.0 * u2 + 320.0 * u

        for j in range(N):
            v = j / (N - 1)
            cos_pv = math.cos(math.pi * v)
            sin_pv = math.sin(math.pi * v)

            x = r * cos_pv
            z = r * sin_pv
            egg_vertices[i][j] = (x, y, z)

            # Współrzędne tekstury (v poziomo wokół obwodu, u pionowo)
            egg_texcoords[i][j] = (v, u)

            # Pochodne cząstkowe do wyznaczenia wektora normalnego
            dx_du = dr_du * cos_pv
            dz_du = dr_du * sin_pv
            dx_dv = -math.pi * r * sin_pv
            dz_dv = math.pi * r * cos_pv

            nx = dy_du * dz_dv
            ny = dz_du * dx_dv - dx_du * dz_dv
            nz = -dy_du * dx_dv

            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            if length > 1e-6:
                nx /= length
                ny /= length
                nz /= length
                # Na drugiej połówce (u > 0.5) odwracamy normalne na zewnątrz
                if u > 0.5:
                    nx, ny, nz = -nx, -ny, -nz
            else:
                # Bieguny jajka
                nx, ny, nz = (0.0, 1.0, 0.0) if abs(u - 0.5) < 1e-3 else (0.0, -1.0, 0.0)

            egg_normals[i][j] = (nx, ny, nz)


def apply_texture(idx):
    if not textures_data:
        return
    width, height, raw_bytes = textures_data[idx]
    glTexImage2D(
        GL_TEXTURE_2D, 0, 3, width, height, 0,
        GL_RGB, GL_UNSIGNED_BYTE, raw_bytes
    )


def startup():
    update_viewport(None, 400, 400)
    glClearColor(0.0, 0.0, 0.0, 1.0)
    glEnable(GL_DEPTH_TEST)

    glMaterialfv(GL_FRONT, GL_AMBIENT, mat_ambient)
    glMaterialfv(GL_FRONT, GL_DIFFUSE, mat_diffuse)
    glMaterialfv(GL_FRONT, GL_SPECULAR, mat_specular)
    glMaterialf(GL_FRONT, GL_SHININESS, mat_shininess)

    glLightfv(GL_LIGHT0, GL_AMBIENT, light_ambient)
    glLightfv(GL_LIGHT0, GL_DIFFUSE, light_diffuse)
    glLightfv(GL_LIGHT0, GL_SPECULAR, light_specular)
    glLightfv(GL_LIGHT0, GL_POSITION, light_position)

    glLightf(GL_LIGHT0, GL_CONSTANT_ATTENUATION, att_constant)
    glLightf(GL_LIGHT0, GL_LINEAR_ATTENUATION, att_linear)
    glLightf(GL_LIGHT0, GL_QUADRATIC_ATTENUATION, att_quadratic)

    glShadeModel(GL_SMOOTH)
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)

    glEnable(GL_TEXTURE_2D)
    glEnable(GL_CULL_FACE)
    glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

    # Jednorazowe wczytanie tekstur z dysku do pamięci RAM
    for path in texture_files:
        try:
            img = Image.open(path)
            raw_bytes = img.tobytes("raw", "RGB", 0, -1)
            textures_data.append((img.size[0], img.size[1], raw_bytes))
            print(f"Załadowano teksturę: {path}")
        except FileNotFoundError:
            print(f"Pominięto (brak pliku): {path}")

    if not textures_data:
        print("BŁĄD: Nie znaleziono żadnego pliku tekstury! Rozpakuj tekstury.zip.")
        sys.exit(-1)

    apply_texture(current_texture_idx)
    generate_egg_data()


def shutdown():
    pass


def draw_square():
    glNormal3f(0.0, 0.0, 1.0)
    glBegin(GL_TRIANGLES)

    glTexCoord2f(0.0, 0.0)
    glVertex3f(-4.0, -4.0, 0.0)
    glTexCoord2f(1.0, 0.0)
    glVertex3f(4.0, -4.0, 0.0)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(4.0, 4.0, 0.0)

    glTexCoord2f(0.0, 0.0)
    glVertex3f(-4.0, -4.0, 0.0)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(4.0, 4.0, 0.0)
    glTexCoord2f(0.0, 1.0)
    glVertex3f(-4.0, 4.0, 0.0)

    glEnd()


def draw_pyramid():
    A = (-4.0, -4.0, -2.0)  # Lewy-dół, UV (0, 0)
    B = (4.0, -4.0, -2.0)   # Prawy-dół, UV (1, 0)
    C = (4.0, 4.0, -2.0)    # Prawy-góra, UV (1, 1)
    D = (-4.0, 4.0, -2.0)   # Lewy-góra, UV (0, 1)
    E = (0.0, 0.0, 3.0)     # Czubek, UV (0.5, 0.5)

    glBegin(GL_TRIANGLES)

    glNormal3f(0.0, 0.0, -1.0)
    glTexCoord2f(0.0, 0.0); glVertex3fv(A)
    glTexCoord2f(0.0, 1.0); glVertex3fv(D)
    glTexCoord2f(1.0, 1.0); glVertex3fv(C)

    glTexCoord2f(0.0, 0.0); glVertex3fv(A)
    glTexCoord2f(1.0, 1.0); glVertex3fv(C)
    glTexCoord2f(1.0, 0.0); glVertex3fv(B)

    # Ściana ukrywana klawiszem H
    if not hide_pyramid_wall:
        glNormal3f(0.0, -0.78, 0.62)
        glTexCoord2f(0.0, 0.0); glVertex3fv(A)
        glTexCoord2f(1.0, 0.0); glVertex3fv(B)
        glTexCoord2f(0.5, 0.5); glVertex3fv(E)

    glNormal3f(0.78, 0.0, 0.62)
    glTexCoord2f(1.0, 0.0); glVertex3fv(B)
    glTexCoord2f(1.0, 1.0); glVertex3fv(C)
    glTexCoord2f(0.5, 0.5); glVertex3fv(E)

    glNormal3f(0.0, 0.78, 0.62)
    glTexCoord2f(1.0, 1.0); glVertex3fv(C)
    glTexCoord2f(0.0, 1.0); glVertex3fv(D)
    glTexCoord2f(0.5, 0.5); glVertex3fv(E)

    glNormal3f(-0.78, 0.0, 0.62)
    glTexCoord2f(0.0, 1.0); glVertex3fv(D)
    glTexCoord2f(0.0, 0.0); glVertex3fv(A)
    glTexCoord2f(0.5, 0.5); glVertex3fv(E)

    glEnd()


def emit_egg_vertex(i, j):
    glNormal3fv(egg_normals[i][j])
    glTexCoord2fv(egg_texcoords[i][j])
    glVertex3fv(egg_vertices[i][j])


def draw_egg():
    half = (N - 1) // 2

    glBegin(GL_TRIANGLES)
    for i in range(N - 1):
        for j in range(N - 1):
            if i < half:
                # Pierwsza połówka (u < 0.5): kolejność standardowa
                emit_egg_vertex(i, j)
                emit_egg_vertex(i + 1, j)
                emit_egg_vertex(i + 1, j + 1)

                emit_egg_vertex(i, j)
                emit_egg_vertex(i + 1, j + 1)
                emit_egg_vertex(i, j + 1)
            else:
                # Druga połówka (u >= 0.5): odwrócona kolejność wierzchołków
                emit_egg_vertex(i, j)
                emit_egg_vertex(i + 1, j + 1)
                emit_egg_vertex(i + 1, j)

                emit_egg_vertex(i, j)
                emit_egg_vertex(i, j + 1)
                emit_egg_vertex(i + 1, j + 1)
    glEnd()


def render(time):
    global theta, phi

    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()

    gluLookAt(viewer[0], viewer[1], viewer[2],
              0.0, 0.0, 0.0, 0.0, 1.0, 0.0)

    if left_mouse_button_pressed:
        theta += delta_x * pix2angle
        phi += delta_y * pix2angle

    glRotatef(theta, 0.0, 1.0, 0.0)
    glRotatef(phi, 1.0, 0.0, 0.0)

    if current_mode == 1:
        draw_square()
    elif current_mode == 2:
        draw_pyramid()
    elif current_mode == 3:
        draw_egg()

    glFlush()


def update_viewport(window, width, height):
    global pix2angle
    if width == 0:
        width = 1
    pix2angle = 360.0 / width

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()

    gluPerspective(70, 1.0, 0.1, 300.0)

    if width <= height:
        glViewport(0, int((height - width) / 2), width, width)
    else:
        glViewport(int((width - height) / 2), 0, height, height)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()


def keyboard_key_callback(window, key, scancode, action, mods):
    global current_mode, hide_pyramid_wall, current_texture_idx

    if action != GLFW_PRESS:
        return

    if key == GLFW_KEY_ESCAPE:
        glfwSetWindowShouldClose(window, GLFW_TRUE)
    elif key == GLFW_KEY_1:
        current_mode = 1
    elif key == GLFW_KEY_2:
        current_mode = 2
    elif key == GLFW_KEY_3:
        current_mode = 3
    elif key == GLFW_KEY_H:
        hide_pyramid_wall = not hide_pyramid_wall
    elif key == GLFW_KEY_T:
        current_texture_idx = (current_texture_idx + 1) % len(textures_data)
        apply_texture(current_texture_idx)


def mouse_motion_callback(window, x_pos, y_pos):
    global delta_x, delta_y
    global mouse_x_pos_old, mouse_y_pos_old

    delta_x = x_pos - mouse_x_pos_old
    mouse_x_pos_old = x_pos

    delta_y = y_pos - mouse_y_pos_old
    mouse_y_pos_old = y_pos


def mouse_button_callback(window, button, action, mods):
    global left_mouse_button_pressed

    if button == GLFW_MOUSE_BUTTON_LEFT and action == GLFW_PRESS:
        left_mouse_button_pressed = 1
    else:
        left_mouse_button_pressed = 0


def main():
    if not glfwInit():
        sys.exit(-1)

    window = glfwCreateWindow(400, 400, __file__, None, None)
    if not window:
        glfwTerminate()
        sys.exit(-1)

    glfwMakeContextCurrent(window)
    glfwSetFramebufferSizeCallback(window, update_viewport)
    glfwSetKeyCallback(window, keyboard_key_callback)
    glfwSetCursorPosCallback(window, mouse_motion_callback)
    glfwSetMouseButtonCallback(window, mouse_button_callback)
    glfwSwapInterval(1)

    startup()
    while not glfwWindowShouldClose(window):
        render(glfwGetTime())
        glfwSwapBuffers(window)
        glfwPollEvents()
    shutdown()

    glfwTerminate()


if __name__ == '__main__':
    main()