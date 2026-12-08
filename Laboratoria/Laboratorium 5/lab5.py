#!/usr/bin/env python3
import sys
import random
import math

from glfw.GLFW import *

from OpenGL.GL import *
from OpenGL.GLU import *


viewer = [0.0, 0.0, 12.0]

theta = 0.0
phi = 0.0
theta2 = math.pi
phi2 = 0.0
pix2angle = 1.0

left_mouse_button_pressed = 0
right_mouse_button_pressed = 0
mouse_x_pos_old = 0
mouse_y_pos_old = 0
delta_x = 0
delta_y = 0

mat_ambient = [1.0, 1.0, 1.0, 1.0]
mat_diffuse = [1.0, 1.0, 1.0, 1.0]
mat_specular = [1.0, 1.0, 1.0, 1.0]
mat_shininess = 20.0

# Wartości domyślne pierwszego źródła światła (do resetu klawiszem R)
light_ambient_default = [0.1, 0.1, 0.0, 1.0]
light_diffuse_default = [0.8, 0.8, 0.0, 1.0]
light_specular_default = [1.0, 1.0, 1.0, 1.0]

# Pierwsze źródło światła (GL_LIGHT0)
light_ambient = list(light_ambient_default)
light_diffuse = list(light_diffuse_default)
light_specular = list(light_specular_default)
light_position = [0.0, 0.0, 10.0, 1.0]

# Drugie źródło światła - czerwone
light1_ambient = [0.1, 0.0, 0.0, 1.0]
light1_diffuse = [1.0, 0.0, 0.0, 1.0]
light1_specular = [1.0, 0.3, 0.3, 1.0]
light1_position = [-8.0, 5.0, -5.0, 1.0]

att_constant = 1.0
att_linear = 0.05
att_quadratic = 0.001

# Edycja składowych koloru światła
color_targets = [
    ("light_ambient", light_ambient),
    ("light_diffuse", light_diffuse),
    ("light_specular", light_specular),
]
current_target_idx = 1  # domyślnie light_diffuse
current_channel_idx = 0  # 0=R, 1=G, 2=B

# Struktury modelu jajka + wektory normalne
N = 30
vertices = [[[0.0] * 3 for _ in range(N)] for _ in range(N)]
colors = [[[0.0] * 3 for _ in range(N)] for _ in range(N)]
normals = [[[0.0] * 3 for _ in range(N)] for _ in range(N)]

show_normals = False
light_radius = 10.0

def generate_model():
    for i in range(N):
        u = i / (N - 1)
        for j in range(N):
            v = j / (N - 1)

            # Parametryzacja jaja (u, v w zakresie [0, 1])
            common_term = (-90 * (u**5) + 225 * (u**4) - 270 * (u**3) + 180 * (u**2) - 45 * u)
            x = common_term * math.cos(math.pi * v)
            y = 160 * (u**4) - 320 * (u**3) + 160 * (u**2) - 5
            z = common_term * math.sin(math.pi * v)
            vertices[i][j] = [x, y, z]

            # Pochodne cząstkowe do wyznaczenia wektora normalnego
            d_common_du = (-450 * (u**4) + 900 * (u**3) - 810 * (u**2) + 360 * u - 45)
            xu = d_common_du * math.cos(math.pi * v)
            xv = math.pi * (-common_term) * math.sin(math.pi * v)

            yu = 640 * (u**3) - 960 * (u**2) + 320 * u
            yv = 0.0

            zu = d_common_du * math.sin(math.pi * v)
            zv = -math.pi * (-common_term) * math.cos(math.pi * v)

            nx = yu * zv - zu * yv
            ny = zu * xv - xu * zv
            nz = xu * yv - yu * xv

            length = math.sqrt(nx**2 + ny**2 + nz**2)

            # Obsługa biegunów oraz odwrócenie normalnych na drugiej połówce jajka
            if length < 1e-6:
                if abs(u - 0.5) < 1e-3:
                    nx, ny, nz = 0.0, 1.0, 0.0   # Górny biegun  u = 0.5, y = 5)
                else:
                    nx, ny, nz = 0.0, -1.0, 0.0  # Dolny biegun (u = 0 lub u = 1, y = -5)
            else:
                nx /= length
                ny /= length
                nz /= length

                if u > 0.5:
                    nx, ny, nz = -nx, -ny, -nz

            normals[i][j] = [nx, ny, nz]


def draw_strip():
    for i in range(N - 1):
        glBegin(GL_TRIANGLE_STRIP)
        for j in range(N):
            glColor3f(*colors[i][j])
            glNormal3f(*normals[i][j])
            glVertex3f(*vertices[i][j])

            glColor3f(*colors[i + 1][j])
            glNormal3f(*normals[i + 1][j])
            glVertex3f(*vertices[i + 1][j])
        glEnd()


def draw_normals():
    glDisable(GL_LIGHTING)
    glColor3f(0.0, 1.0, 0.0)
    glBegin(GL_LINES)
    for i in range(N):
        for j in range(N):
            vx, vy, vz = vertices[i][j]
            nx, ny, nz = normals[i][j]
            glVertex3f(vx, vy, vz)
            glVertex3f(vx + nx, vy + ny, vz + nz)
    glEnd()
    glEnable(GL_LIGHTING)


def draw_light_source(x, y, z, color):
    glPushMatrix()
    glTranslatef(x, y, z)
    glDisable(GL_LIGHTING)
    glColor3f(color[0], color[1], color[2])
    quadric = gluNewQuadric()
    gluQuadricDrawStyle(quadric, GLU_LINE)
    gluSphere(quadric, 0.5, 6, 5)
    gluDeleteQuadric(quadric)
    glEnable(GL_LIGHTING)
    glPopMatrix()


def startup():
    update_viewport(None, 600, 600)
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

    # Konfiguracja drugiego źródła światła (GL_LIGHT1)
    glLightfv(GL_LIGHT1, GL_AMBIENT, light1_ambient)
    glLightfv(GL_LIGHT1, GL_DIFFUSE, light1_diffuse)
    glLightfv(GL_LIGHT1, GL_SPECULAR, light1_specular)
    glLightfv(GL_LIGHT1, GL_POSITION, light1_position)

    glLightf(GL_LIGHT1, GL_CONSTANT_ATTENUATION, att_constant)
    glLightf(GL_LIGHT1, GL_LINEAR_ATTENUATION, att_linear)
    glLightf(GL_LIGHT1, GL_QUADRATIC_ATTENUATION, att_quadratic)

    glShadeModel(GL_SMOOTH)
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_LIGHT1)

    generate_model()


def shutdown():
    pass


def render(time):
    global theta, phi, theta2, phi2

    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()

    gluLookAt(viewer[0], viewer[1], viewer[2],
              0.0, 0.0, 0.0, 0.0, 1.0, 0.0)

    if left_mouse_button_pressed:
        theta += delta_x * pix2angle * (math.pi / 180.0)
        phi += delta_y * pix2angle * (math.pi / 180.0)

    if right_mouse_button_pressed:
        theta2 += delta_x * pix2angle * (math.pi / 180.0)
        phi2 += delta_y * pix2angle * (math.pi / 180.0)

    # Położenie pierwszego źródła światła
    xs0 = light_radius * math.cos(theta) * math.cos(phi)
    ys0 = light_radius * math.sin(phi)
    zs0 = light_radius * math.sin(theta) * math.cos(phi)
    light_position[0], light_position[1], light_position[2] = xs0, ys0, zs0

    # Położenie drugiego źródła światła
    xs1 = light_radius * math.cos(theta2) * math.cos(phi2)
    ys1 = light_radius * math.sin(phi2)
    zs1 = light_radius * math.sin(theta2) * math.cos(phi2)
    light1_position[0], light1_position[1], light1_position[2] = xs1, ys1, zs1

    glLightfv(GL_LIGHT0, GL_AMBIENT, light_ambient)
    glLightfv(GL_LIGHT0, GL_DIFFUSE, light_diffuse)
    glLightfv(GL_LIGHT0, GL_SPECULAR, light_specular)
    glLightfv(GL_LIGHT0, GL_POSITION, light_position)

    glLightfv(GL_LIGHT1, GL_POSITION, light1_position)

    # Wizualizacja źródeł światła
    draw_light_source(xs0, ys0, zs0, light_diffuse)
    draw_light_source(xs1, ys1, zs1, light1_diffuse)

    # Rysowanie modelu jajka (GL_TRIANGLE_STRIP)
    draw_strip()
    if show_normals:
        draw_normals()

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
    global current_target_idx, current_channel_idx, show_normals

    if action == GLFW_PRESS or action == GLFW_REPEAT:
        if key == GLFW_KEY_ESCAPE:
            glfwSetWindowShouldClose(window, GLFW_TRUE)

        elif key == GLFW_KEY_C and action == GLFW_PRESS:
            current_channel_idx = (current_channel_idx + 1) % 3
            if current_channel_idx == 0:
                current_target_idx = (current_target_idx + 1) % len(color_targets)
            name, vals = color_targets[current_target_idx]
            channel_name = ["R", "G", "B"][current_channel_idx]
            print(f"Wybrano: {name}[{channel_name}] = {vals[current_channel_idx]:.1f}")

        elif key == GLFW_KEY_UP:
            name, vals = color_targets[current_target_idx]
            vals[current_channel_idx] = min(1.0, round(vals[current_channel_idx] + 0.1, 1))
            print(f"{name}: {vals[:3]}")

        elif key == GLFW_KEY_DOWN:
            name, vals = color_targets[current_target_idx]
            vals[current_channel_idx] = max(0.0, round(vals[current_channel_idx] - 0.1, 1))
            print(f"{name}: {vals[:3]}")

        elif key == GLFW_KEY_R and action == GLFW_PRESS:
            light_ambient[:] = light_ambient_default
            light_diffuse[:] = light_diffuse_default
            light_specular[:] = light_specular_default
            print("Zresetowano składowe GL_LIGHT0 do wartości domyślnych.")

        elif key == GLFW_KEY_N and action == GLFW_PRESS:
            show_normals = not show_normals


def mouse_motion_callback(window, x_pos, y_pos):
    global delta_x, delta_y
    global mouse_x_pos_old, mouse_y_pos_old

    delta_x = x_pos - mouse_x_pos_old
    mouse_x_pos_old = x_pos

    delta_y = y_pos - mouse_y_pos_old
    mouse_y_pos_old = y_pos


def mouse_button_callback(window, button, action, mods):
    global left_mouse_button_pressed, right_mouse_button_pressed

    if button == GLFW_MOUSE_BUTTON_LEFT:
        left_mouse_button_pressed = 1 if action == GLFW_PRESS else 0
    elif button == GLFW_MOUSE_BUTTON_RIGHT:
        right_mouse_button_pressed = 1 if action == GLFW_PRESS else 0


def main():
    if not glfwInit():
        sys.exit(-1)

    window = glfwCreateWindow(600, 600, __file__, None, None)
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