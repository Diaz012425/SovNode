"""Consola de la biblioteca:  python cli.py buscar --autor borges | reporte | vencidos"""
import argparse
import sys
from datetime import date

from datos_ejemplo import crear_biblioteca_ejemplo
from persistencia import cargar, guardar
from reportes import prestamos_vencidos_texto, resumen_catalogo


def cmd_buscar(args, cat, soc, ges) -> int:
    libros = cat.buscar_por_autor(args.autor) if args.autor else cat.buscar_por_titulo(args.titulo or "")
    for l in libros:
        print("%s - %s (%d) [%s]" % (l.titulo, l.autor, l.anio, l.isbn))
    return 0 if libros else 1


def cmd_reporte(args, cat, soc, ges) -> int:
    print(resumen_catalogo(cat))
    return 0


def cmd_vencidos(args, cat, soc, ges) -> int:
    print(prestamos_vencidos_texto(ges, date.today()))
    return 0


def abrir(ruta):
    if ruta:
        cat, soc, ges = cargar(ruta)
    else:
        cat, soc, ges = crear_biblioteca_ejemplo()
    return cat, soc, ges


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Biblioteca")
    ap.add_argument("--datos", help="archivo JSON (si no, datos de ejemplo)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("buscar")
    b.add_argument("--autor")
    b.add_argument("--titulo")
    sub.add_parser("reporte")
    sub.add_parser("vencidos")
    g = sub.add_parser("guardar")
    g.add_argument("ruta")
    args = ap.parse_args(argv)
    cat, soc, ges = abrir(args.datos)
    if args.cmd == "guardar":
        guardar(args.ruta, cat, soc, ges)
        return 0
    return {"buscar": cmd_buscar, "reporte": cmd_reporte, "vencidos": cmd_vencidos}[args.cmd](args, cat, soc, ges)


if __name__ == "__main__":
    sys.exit(main())
