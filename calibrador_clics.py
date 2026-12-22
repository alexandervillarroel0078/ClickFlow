# calibrador_clics.py
# Instalar:  pip install pyautogui opencv-python pillow
# Ejecutar:  python calibrador_clics.py
# DETENER:   lleva el mouse a la esquina superior izquierda de la pantalla

import json
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import cv2
import numpy as np
import pyautogui as pg
from PIL import Image

pg.FAILSAFE = True
pg.PAUSE = 0.05

CARPETA = Path(__file__).resolve().parent / "calibracion"
ARCHIVO = CARPETA / "pasos.json"
PARECIDO = 0.95  # qué tan idéntico debe verse el botón (0 a 1)
ANCHO, ALTO = 110, 24  # tamaño de la foto que se toma de cada botón


class Detenido(Exception):
    pass


class App:
    def __init__(self, root):
        self.root = root
        self.pasos = []
        self.marcas = []
        self.parar = threading.Event()
        self.ocupado = False
        CARPETA.mkdir(exist_ok=True)

        root.title("Calibrador de clics")
        root.attributes("-topmost", True)

        f = ttk.Frame(root, padding=10)
        f.pack(fill="both", expand=True)

        fila = ttk.Frame(f)
        fila.pack(fill="x")
        ttk.Label(fila, text="Nombre").grid(row=0, column=0, sticky="w")
        ttk.Label(fila, text="Espera después (s)").grid(row=0, column=1, sticky="w")
        self.nombre = ttk.Entry(fila, width=24)
        self.nombre.grid(row=1, column=0, padx=(0, 6))
        self.espera = ttk.Entry(fila, width=10)
        self.espera.insert(0, "2")
        self.espera.grid(row=1, column=1, padx=(0, 6), sticky="w")
        self.verificar = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            f, text="Verificar por imagen (si el botón no aparece, se detiene)",
            variable=self.verificar,
        ).pack(anchor="w", pady=4)

        b1 = ttk.Frame(f)
        b1.pack(fill="x", pady=4)
        self.botones = []
        self._boton(b1, "Agregar paso", self.agregar)
        self._boton(b1, "Recalibrar", self.recalibrar)
        self._boton(b1, "Aplicar cambios", self.aplicar)

        columnas = ("n", "nombre", "pos", "espera", "ver")
        self.tabla = ttk.Treeview(f, columns=columnas, show="headings", height=7)
        for c, t, w in zip(columnas, ("#", "Paso", "Posición", "Espera", "Verifica"),
                           (30, 160, 90, 60, 60)):
            self.tabla.heading(c, text=t)
            self.tabla.column(c, width=w)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.al_seleccionar)

        b2 = ttk.Frame(f)
        b2.pack(fill="x", pady=4)
        self._boton(b2, "Subir", lambda: self.mover(-1))
        self._boton(b2, "Bajar", lambda: self.mover(1))
        self._boton(b2, "Quitar", self.quitar)
        self._boton(b2, "Ver puntos", self.ver_puntos)

        b3 = ttk.Frame(f)
        b3.pack(fill="x", pady=4)
        ttk.Label(b3, text="Repeticiones").pack(side="left")
        self.veces = ttk.Entry(b3, width=6)
        self.veces.insert(0, "3")
        self.veces.pack(side="left", padx=6)
        self._boton(b3, "Simular (sin clics)", lambda: self.iniciar(True))
        self._boton(b3, "INICIAR", lambda: self.iniciar(False))

        self.estado = tk.StringVar(value="Agrega el primer paso.")
        ttk.Label(f, textvariable=self.estado, wraplength=420,
                  font=("", 11, "bold")).pack(anchor="w", pady=6)
        ttk.Label(f, text="Para detener: mouse a la esquina superior izquierda").pack(anchor="w")

        self.cargar()

    # ---------- utilidades ----------
    def _boton(self, padre, texto, accion):
        b = ttk.Button(padre, text=texto, command=accion)
        b.pack(side="left", padx=2)
        self.botones.append(b)

    def decir(self, texto):
        self.root.after(0, self.estado.set, texto)

    def bloquear(self, si):
        self.ocupado = si
        for b in self.botones:
            b.config(state="disabled" if si else "normal")

    def leer_espera(self):
        try:
            v = float(self.espera.get().replace(",", "."))
            if 0 <= v <= 600:
                return v
        except ValueError:
            pass
        messagebox.showerror("Espera", "Escribe los segundos, por ejemplo 2 o 1.5")
        return None

    def indice(self):
        sel = self.tabla.selection()
        if not sel:
            self.estado.set("Primero selecciona un paso de la lista.")
            return None
        return self.tabla.index(sel[0])

    def refrescar(self, elegir=None):
        self.tabla.delete(*self.tabla.get_children())
        for i, p in enumerate(self.pasos, 1):
            fila = self.tabla.insert("", "end", values=(
                i, p["nombre"], f'{p["x"]}, {p["y"]}', f'{p["espera"]} s',
                "Sí" if p["verificar"] else "No"))
            if elegir == i - 1:
                self.tabla.selection_set(fila)
        ARCHIVO.write_text(json.dumps(self.pasos, ensure_ascii=False, indent=2),
                           encoding="utf-8")

    def cargar(self):
        if ARCHIVO.exists():
            try:
                self.pasos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
                self.refrescar()
                self.estado.set("Calibración anterior cargada.")
            except (ValueError, KeyError):
                self.pasos = []

    # ---------- edición de pasos ----------
    def al_seleccionar(self, _):
        sel = self.tabla.selection()
        if not sel:
            return
        p = self.pasos[self.tabla.index(sel[0])]
        self.nombre.delete(0, "end")
        self.nombre.insert(0, p["nombre"])
        self.espera.delete(0, "end")
        self.espera.insert(0, str(p["espera"]))
        self.verificar.set(p["verificar"])

    def agregar(self):
        espera = self.leer_espera()
        if espera is None:
            return
        nombre = self.nombre.get().strip() or f"Paso {len(self.pasos) + 1}"
        paso = {"nombre": nombre, "espera": espera, "verificar": self.verificar.get()}
        self.capturar(paso, nuevo=True)

    def recalibrar(self):
        i = self.indice()
        if i is not None:
            self.capturar(self.pasos[i], nuevo=False)

    def aplicar(self):
        i = self.indice()
        espera = self.leer_espera() if i is not None else None
        if espera is None:
            return
        self.pasos[i].update(nombre=self.nombre.get().strip() or f"Paso {i + 1}",
                             espera=espera, verificar=self.verificar.get())
        self.refrescar(i)
        self.estado.set("Cambios guardados.")

    def mover(self, d):
        i = self.indice()
        if i is None or not 0 <= i + d < len(self.pasos):
            return
        self.pasos[i], self.pasos[i + d] = self.pasos[i + d], self.pasos[i]
        self.refrescar(i + d)

    def quitar(self):
        i = self.indice()
        if i is not None:
            self.pasos.pop(i)
            self.refrescar()

    def capturar(self, paso, nuevo, seg=8):
        self.bloquear(True)

        def cuenta(n):
            if n:
                self.estado.set(f'Pon el mouse sobre "{paso["nombre"]}" y no lo muevas: {n}')
                self.root.after(1000, cuenta, n - 1)
                return
            try:
                p = pg.position()
                x, y = int(p.x), int(p.y)
                # aparta el mouse para fotografiar el botón sin resaltado
                pg.moveTo(max(x - 350, 50), max(y, 5))
                time.sleep(0.6)
                img = CARPETA / f"img_{int(time.time() * 1000)}.png"
                pg.screenshot(region=(max(x - ANCHO // 2, 0), max(y - ALTO // 2, 0),
                                      ANCHO, ALTO)).save(img)
                paso.update(x=x, y=y, img=img.name)
                if nuevo:
                    self.pasos.append(paso)
                self.refrescar()
                self.nombre.delete(0, "end")
                self.verificar.set(True)
                self.estado.set(f'"{paso["nombre"]}" guardado en {x}, {y}.')
            except Exception as e:
                self.estado.set(f"No se pudo capturar: {e}")
            finally:
                self.bloquear(False)

        cuenta(seg)

    # ---------- ver dónde va a presionar ----------
    def ver_puntos(self):
        self.ocultar_puntos()
        for i, p in enumerate(self.pasos, 1):
            m = tk.Toplevel(self.root)
            m.overrideredirect(True)
            m.attributes("-topmost", True)
            m.geometry(f'30x30+{p["x"] - 15}+{p["y"] - 15}')
            tk.Label(m, text=str(i), bg="#d62828", fg="white",
                     font=("", 13, "bold")).pack(fill="both", expand=True)
            self.marcas.append(m)
        self.root.after(5000, self.ocultar_puntos)

    def ocultar_puntos(self):
        for m in self.marcas:
            m.destroy()
        self.marcas = []

    # ---------- ejecución ----------
    def iniciar(self, simular):
        if not self.pasos:
            self.estado.set("No hay pasos calibrados.")
            return
        try:
            n = int(self.veces.get())
            if n < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Repeticiones", "Escribe un número entero mayor que 0")
            return
        if simular:
            n = 1
        elif not messagebox.askyesno(
                "Confirmar", f"Se harán {n} repeticiones de {len(self.pasos)} pasos.\n"
                             "Lo eliminado no se puede recuperar. ¿Continuar?"):
            return
        self.ocultar_puntos()
        self.bloquear(True)
        pasos = [dict(p) for p in self.pasos]
        threading.Thread(target=self.correr, args=(pasos, n, simular), daemon=True).start()

    def dormir(self, seg, texto):
        fin = time.time() + seg
        while (resta := fin - time.time()) > 0:
            pg.failSafeCheck()
            self.decir(f"{texto} (espera {resta:.1f} s)")
            time.sleep(min(0.1, resta))

    def buscar(self, paso, seg=4):
        modelo = np.array(Image.open(CARPETA / paso["img"]).convert("RGB"))
        fin = time.time() + seg
        while time.time() < fin:
            pg.failSafeCheck()
            # se queda con el MEJOR parecido, no con el primero que se parezca
            pantalla = np.array(pg.screenshot().convert("RGB"))
            x0, y0 = max(paso["x"] - 250, 0), max(paso["y"] - 300, 0)
            zona = pantalla[y0:paso["y"] + 300, x0:paso["x"] + 250]
            res = cv2.matchTemplate(zona, modelo, cv2.TM_CCOEFF_NORMED)
            _, parecido, _, (mx, my) = cv2.minMaxLoc(res)
            if parecido >= PARECIDO:
                return x0 + mx + ANCHO // 2, y0 + my + ALTO // 2
            time.sleep(0.3)
        raise Detenido(f'No apareció "{paso["nombre"]}". Me detuve sin hacer clic.')

    def correr(self, pasos, n, simular):
        hechas = 0
        try:
            self.dormir(4, "Preparando, deja visible el navegador")
            for v in range(1, n + 1):
                for i, p in enumerate(pasos, 1):
                    texto = f'Vuelta {v}/{n} - paso {i}: {p["nombre"]}'
                    self.decir(texto)
                    x, y = p["x"], p["y"]
                    if p["verificar"] and not simular:
                        x, y = self.buscar(p)
                    pg.moveTo(x, y, duration=0.3)
                    time.sleep(0.4)
                    if not simular:
                        pg.click()
                    self.dormir(p["espera"], texto)
                hechas = v
            self.decir("Simulación terminada." if simular
                       else f"Listo: {hechas} repeticiones completas.")
        except pg.FailSafeException:
            self.decir(f"Detenido por ti. Completas: {hechas}.")
        except Detenido as e:
            self.decir(f"{e} Completas: {hechas}.")
        except Exception as e:
            self.decir(f"Error: {e}. Completas: {hechas}.")
        finally:
            self.root.after(0, self.bloquear, False)


if __name__ == "__main__":
    ventana = tk.Tk()
    App(ventana)
    ventana.mainloop()
