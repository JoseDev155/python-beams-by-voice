import speech_recognition as sr
import numpy as np
import matplotlib.pyplot as plt
from anastruct import SystemElements
from myfunctions import *

# computadora dibuja una viga de 4 tramos

# la longitud del tramo uno es de 2.2 metros
# la longitud del tramo dos es de 3.2 metros
# la longitud del tramo tres es de 2.5 metros
# la longitud del tramo cuatro es de 3 metros
# la carga distribuida en cada tramo es de 400

# la carga distribuida es de 400

# el apoyo en el extremo derecho es empotrado
# el apoyo en el extremo izquierdo es empotrado
# el apoyo en ambos extremos es empotrado
# ----

N_tramos, L_tramos, q0, fixed = obtener_instrucciones_por_voz(fase=1)

# N_tramos, L_tramos, q0, fixed = 5, [2.2, 3.2, 2.5, 4.1, 3.2], 200, 0

print("Numero de tramos:", N_tramos)
for i in range(N_tramos):
    print(f"Longitud del tramo {i+1}: {L_tramos[i]} m")
print("Carga distribuida:", q0, "kg/m")
if fixed == 1:
    print("Apoyo izquierdo: empotrado")
elif fixed == 2:
    print("Apoyo derecho: empotrado")
elif fixed == 3:
    print("Ambos apoyos: empotrados")
elif fixed == 0:
    print("Apoyos: fijos")

ss = SystemElements()

Lacumulado = np.cumsum(L_tramos)

for i in range(N_tramos):
    if i == 0:
        ss.add_element(location=[[0, 0], [Lacumulado[i], 0]])
    else:
        ss.add_element(location=[[Lacumulado[i-1], 0], [Lacumulado[i], 0]])
if fixed == 1:
    ss.add_support_fixed(node_id=1)
    for i in range(N_tramos+1-1):
        ss.add_support_hinged(node_id=int(i+1+1))
elif fixed == 2:
    ss.add_support_fixed(node_id=-1)
    for i in range(N_tramos+1-1):
        ss.add_support_hinged(node_id=int(i+1))
elif fixed == 3:
    ss.add_support_fixed(node_id=1)
    ss.add_support_fixed(node_id=-1)
    for i in range(N_tramos+1-2):
        ss.add_support_hinged(node_id=int(i+1+1))
else:
    for i in range(N_tramos+1):
        ss.add_support_hinged(node_id=int(i+1))

escala = 0.55
structure = ss.show_structure(show=False, scale=escala)
plt.savefig("img\\1_estructure.png")

for i in range(N_tramos):
    ss.q_load(element_id=int(i+1), q=-q0)
loads = ss.show_structure(show=False, scale=escala)
plt.savefig("img\\2_loads.png")

# muestrame las reacciones en los apoyos
# muestrame el diagrama de momentos flectores
# muestrame el diagrama de fuerzas cortantes
# muestrame la deformada de la viga
# genera el reporte
# Finaliza el programa

while True:
    R, M, V, d, docxword, end = obtener_instrucciones_por_voz(fase=2)
    if R:
        ss.solve()
        reaction = ss.show_reaction_force(show=False, scale=escala)
        plt.savefig("img\\3_ReactionForce.png")
        plt.show()
    elif M:
        bending = ss.show_bending_moment(show=False, scale=escala)
        plt.savefig("img\\4_BendingMoment.png")
        plt.show()
    elif V:
        shear = ss.show_shear_force(show=False, scale=escala)
        plt.savefig("img\\5_ShearForce.png")
        plt.show()
    elif d:
        # axial = ss.show_axial_force(show=False, scale=escala)
        # plt.savefig("6_AxialForce.png")
        displacement = ss.show_displacement(show=False, scale=escala)
        plt.savefig("img\\7_Displacement.png")
        plt.show()
    elif docxword:
        generar_reporte(N_tramos, L_tramos, q0, fixed)
    elif end:
        print("Finalizando el programa.")
        break