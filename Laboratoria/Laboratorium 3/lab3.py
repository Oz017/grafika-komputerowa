#!/usr/bin/env python3
import sys
import random
import math

from glfw.GLFW import *

from OpenGL.GL import *
from OpenGL.GLU import *

N = 30
vertices = [[[0.0] * 3 for _ in range(N)] for _ in range(N)]
colors = [[[0.0] * 3 for _ in range(N)] for _ in range(N)]
render_mode = 4
is_donut = True     # False = bajo jajo
is_smooth = True
animate = True

def generate_colors():
    for i in range(N):
        for j in range(N):
            colors[i][j] = [random.random(), random.random(), random.random()]

    # Eliminacja artefaktów na łączeniach
    for i in range(N):
        colors[i][N - 1] = colors[i][0]  # Zamknięcie wzdłuż v
    for j in range(N):
        colors[N - 1][j] = colors[0][j]  # Zamknięcie wzdłuż u

def generate_model():
    R = 3.5  # Duży promień donuta
    r = 1.5  # Mały promień donuta

    for i in range(N):
        u_norm = i / (N - 1)
        for j in range(N):
            v_norm = j / (N - 1)

            if is_donut:
                # Parametryzacja donuta: u, v w zakresie [0, 2*pi]
                u = u_norm * 2.0 * math.pi
                v = v_norm * 2.0 * math.pi

                x = (R + r * math.cos(v)) * math.cos(u)
                y = (R + r * math.cos(v)) * math.sin(u)
                z = r * math.sin(v)
            else:
                # Parametryzacja jaja: u, v w zakresie [0, 1]
                u = u_norm
                v = v_norm
                common_term = (-90 * (u**5) + 225 * (u**4) - 270 * (u**3) + 180 * (u**2) - 45 * u)
                x = common_term * math.cos(math.pi * v)
                y = 160 * (u**4) - 320 * (u**3) + 160 * (u**2) - 5
                z = common_term * math.sin(math.pi * v)

            vertices[i][j] = [x, y, z]


def draw_points():
    glPointSize(3.0)
    glBegin(GL_POINTS)
    glColor3f(1.0, 1.0, 1.0)
    for i in range(N):
        for j in range(N):
            glVertex3f(*vertices[i][j])
    glEnd()

def spin(angle):
    glRotatef(angle, 1.0,0.0,0.0)
    glRotatef(angle, 0.0,1.0,0.0)
    glRotatef(angle, 0.0,0.0,1.0)


def draw_lines():
    glBegin(GL_LINES)
    glColor3f(0.8, 0.8, 0.8)
    for i in range(N):
        for j in range(N):
            if i + 1 < N:
                glVertex3f(*vertices[i][j])
                glVertex3f(*vertices[i + 1][j])
            if j + 1 < N:
                glVertex3f(*vertices[i][j])
                glVertex3f(*vertices[i][j + 1])
    glEnd()


def draw_triangles():
    glBegin(GL_TRIANGLES)
    for i in range(N - 1):
        for j in range(N - 1):
            # Trójkąt 1
            glColor3f(*colors[i][j])
            glVertex3f(*vertices[i][j])
            glColor3f(*colors[i + 1][j])
            glVertex3f(*vertices[i + 1][j])
            glColor3f(*colors[i][j + 1])
            glVertex3f(*vertices[i][j + 1])

            # Trójkąt dopełniający
            glColor3f(*colors[i + 1][j])
            glVertex3f(*vertices[i + 1][j])
            glColor3f(*colors[i + 1][j + 1])
            glVertex3f(*vertices[i + 1][j + 1])
            glColor3f(*colors[i][j + 1])
            glVertex3f(*vertices[i][j + 1])
    glEnd()

def draw_strip():
    for i in range(N - 1):
        glBegin(GL_TRIANGLE_STRIP)
        for j in range(N):
            glColor3f(*colors[i][j])
            glVertex3f(*vertices[i][j])
            glColor3f(*colors[i + 1][j])
            glVertex3f(*vertices[i + 1][j])
        glEnd()

def startup():
    update_viewport(None, 400, 400)
    glClearColor(0.0, 0.0, 0.0, 1.0)
    glEnable(GL_DEPTH_TEST)
    generate_colors()
    generate_model()

def shutdown():
    pass


def axes():
    glBegin(GL_LINES)

    glColor3f(1.0, 0.0, 0.0)
    glVertex3f(-5.0, 0.0, 0.0)
    glVertex3f(5.0, 0.0, 0.0)

    glColor3f(0.0, 1.0, 0.0)
    glVertex3f(0.0, -5.0, 0.0)
    glVertex3f(0.0, 5.0, 0.0)

    glColor3f(0.0, 0.0, 1.0)
    glVertex3f(0.0, 0.0, -5.0)
    glVertex3f(0.0, 0.0, 5.0)

    glEnd()


def render(time):
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()

    glShadeModel(GL_SMOOTH if is_smooth else GL_FLAT)

    if animate:
        spin(time * 180.0 / math.pi)

    axes()

    if render_mode == 1:
        draw_points()
    elif render_mode == 2:
        draw_lines()
    elif render_mode == 3:
        draw_triangles()
    elif render_mode == 4:
        draw_strip()

    glFlush()


def update_viewport(window, width, height):
    if width == 0:
        width = 1
    if height == 0:
        height = 1
    aspect_ratio = width / height

    glMatrixMode(GL_PROJECTION)
    glViewport(0, 0, width, height)
    glLoadIdentity()

    if width <= height:
        glOrtho(-7.5, 7.5, -7.5 / aspect_ratio, 7.5 / aspect_ratio, 7.5, -7.5)
    else:
        glOrtho(-7.5 * aspect_ratio, 7.5 * aspect_ratio, -7.5, 7.5, 7.5, -7.5)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()


def main():
    if not glfwInit():
        sys.exit(-1)

    window = glfwCreateWindow(400, 400, __file__, None, None)
    if not window:
        glfwTerminate()
        sys.exit(-1)

    glfwMakeContextCurrent(window)
    glfwSetFramebufferSizeCallback(window, update_viewport)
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
