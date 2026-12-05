p='project_lane.py'
s=open(p,encoding='utf-8').read()
a='    "- S3D.caja(ancho X, alto Y, fondo Z, {radio, bisel, material}) -> caja con bordes redondeados, centrada en su origen. Es la pieza principal: cascos, cabinas, torretas (radio grande = redondeada), paredes, bloques. Los bordes biselados son lo que da aspecto de objeto real.\\n"\n'
assert a in s
b='''    "- S3D.loft(secciones, {suave, material}) -> FORMA PRINCIPAL por SECCIONES (casco, chasis, carroceria, torreta, fuselaje, cabina, casco de barco): "
    "secciones = [{x, y, ancho, alto, forma}, ...] de atras hacia adelante; cada una es un corte transversal: x = posicion a lo largo, y = altura del CENTRO del corte, ancho (en Z), alto (en Y), "
    "forma = cuan cuadrada es (2 ovalo, 3 redondeada, 6-10 casi caja). Entre dos secciones el cuerpo se estira en linea recta, asi que donde cambian de golpe queda una ARISTA viva (placa frontal inclinada, quiebre de proa, parabrisas); suave:true redondea las uniones. "
    "ES MEJOR QUE S3D.caja para lo grande: da planos inclinados y siluetas reales. Ejemplo de CASCO de tanque (popa -> proa, laterales rectos y placa frontal inclinada): "
    "S3D.loft([{x:-1.25,y:0.6,ancho:0.84,alto:0.26,forma:6},{x:-1.1,y:0.68,ancho:1.06,alto:0.46,forma:8},{x:0.75,y:0.68,ancho:1.06,alto:0.46,forma:8},{x:1.15,y:0.58,ancho:0.94,alto:0.28,forma:7},{x:1.36,y:0.5,ancho:0.82,alto:0.1,forma:6}],{material:pintura}). "
    "TORRETA fundida (ovalada, ancha atras, estrecha adelante): S3D.loft([{x:-0.62,y:1.05,ancho:0.62,alto:0.3,forma:3},{x:-0.4,y:1.07,ancho:0.92,alto:0.36,forma:3.4},{x:0.05,y:1.07,ancho:0.88,alto:0.34,forma:3.4},{x:0.4,y:1.06,ancho:0.62,alto:0.28,forma:3},{x:0.52,y:1.06,ancho:0.44,alto:0.22,forma:2.6}],{material:pintura}). "
    "El cuerpo de arriba (torreta) debe TOCAR al de abajo: su parte baja (y - alto/2) un poco por DEBAJO de la parte alta del casco (y + alto/2).\\n"
    "- S3D.caja(ancho X, alto Y, fondo Z, {radio, bisel, material}) -> caja con bordes redondeados, centrada en su origen, con juntas de panel y remaches automaticos. Para piezas chicas y planas (cajas de herramientas, paneles, bloques, paredes); para casco, torreta y carroceria usa S3D.loft.\\n"
'''
s=s.replace(a,b,1)
a2='''    "// 1) pieza principal y piezas grandes: const p = S3D.caja(...); p.position.set(x,y,z); obj.add(p); ... (en pares donde haya simetria)\\n"'''
assert a2 in s
s=s.replace(a2,'''    "// 1) FORMA principal con S3D.loft (casco, torreta, carroceria: planos inclinados y aristas reales) y piezas chicas con S3D.caja; obj.add(...); en pares donde haya simetria\\n"''',1)
open(p,'w',encoding='utf-8').write(s)
