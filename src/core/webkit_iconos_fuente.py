# -*- coding: utf-8 -*-
"""Fuente de los iconos del kit web de SovNode (dibujo original, 24x24, trazo). Genera webkit_iconos.svg.
Cada icono: lista de elementos SVG. Los que llevan relleno lo indican con fill="currentColor" y stroke="none"."""

F = 'fill="currentColor" stroke="none"'

I = {
 # --- contacto / informacion
 "telefono": ['<path d="M5 4h3.2l1.8 4.6-2.3 1.5a11 11 0 0 0 6.2 6.2l1.5-2.3L20 15.8V19a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>'],
 "correo": ['<rect x="3" y="5" width="18" height="14" rx="2"/>', '<path d="M3.5 7l8.5 6 8.5-6"/>'],
 "ubicacion": ['<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/>', '<circle cx="12" cy="9.5" r="2.5"/>'],
 "reloj": ['<circle cx="12" cy="12" r="9"/>', '<path d="M12 7v5l3.2 2"/>'],
 "calendario": ['<rect x="3" y="5" width="18" height="16" rx="2"/>', '<path d="M3 10h18M8 3v4M16 3v4"/>', f'<circle cx="8" cy="14.5" r="1" {F}/>', f'<circle cx="12" cy="14.5" r="1" {F}/>', f'<circle cx="16" cy="14.5" r="1" {F}/>'],
 "mapa": ['<path d="M3 6.5l6-2.5 6 2.5 6-2.5v13.5l-6 2.5-6-2.5-6 2.5z"/>', '<path d="M9 4v13.5M15 6.5V20"/>'],
 "chat": ['<path d="M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-8.5L6 20.5V17H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/>', '<path d="M8 9h8M8 12.5h5"/>'],
 "auriculares": ['<path d="M4 15v-3a8 8 0 0 1 16 0v3"/>', '<rect x="3" y="14" width="4" height="6.5" rx="1.6"/>', '<rect x="17" y="14" width="4" height="6.5" rx="1.6"/>'],
 "megafono": ['<path d="M3.5 10v4h3l7.5 4.5v-13L6.5 10z"/>', '<path d="M17 9.2a4 4 0 0 1 0 5.6M6.5 14l1.2 5h2.6l-1-4.4"/>'],
 "mundo": ['<circle cx="12" cy="12" r="9"/>', '<path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3z"/>'],
 # --- personas / confianza
 "usuario": ['<circle cx="12" cy="8" r="4"/>', '<path d="M4 21a8 8 0 0 1 16 0"/>'],
 "grupo": ['<circle cx="9" cy="8" r="3.5"/>', '<path d="M2.5 20a6.5 6.5 0 0 1 13 0"/>', '<circle cx="17" cy="9" r="2.6"/>', '<path d="M16.5 14.3a5 5 0 0 1 5 5.2"/>'],
 "estrella": ['<path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z"/>'],
 "corazon": ['<path d="M12 20s-7.5-4.6-9.2-9.4A4.9 4.9 0 0 1 12 6.4a4.9 4.9 0 0 1 9.2 4.2C19.5 15.4 12 20 12 20z"/>'],
 "check": ['<circle cx="12" cy="12" r="9"/>', '<path d="M8 12.4l2.8 2.8L16.2 9.6"/>'],
 "escudo": ['<path d="M12 3l8 3v6c0 4.6-3.4 8-8 9-4.6-1-8-4.4-8-9V6z"/>', '<path d="M8.6 12l2.4 2.4 4.4-4.6"/>'],
 "candado": ['<rect x="5" y="11" width="14" height="10" rx="2"/>', '<path d="M8 11V7.5a4 4 0 0 1 8 0V11M12 15v2.2"/>'],
 "trofeo": ['<path d="M8 4h8v5a4 4 0 0 1-8 0z"/>', '<path d="M8 5.5H5.2A3 3 0 0 0 8.2 10M16 5.5h2.8a3 3 0 0 1-3 4.5M12 13v4M8.5 21h7M9.5 17h5v4h-5z"/>'],
 "diana": ['<circle cx="12" cy="12" r="9"/>', '<circle cx="12" cy="12" r="5"/>', f'<circle cx="12" cy="12" r="1.6" {F}/>'],
 # --- negocio / dinero / tienda
 "carrito": ['<path d="M3 4h2.2l2.3 10.5h10.8l2-7.5H6.2"/>', '<circle cx="9.5" cy="19" r="1.6"/>', '<circle cx="17" cy="19" r="1.6"/>'],
 "bolsa": ['<path d="M5 8h14l-1.1 12.1a1 1 0 0 1-1 .9H7.1a1 1 0 0 1-1-.9z"/>', '<path d="M9 10V7a3 3 0 0 1 6 0v3"/>'],
 "etiqueta": ['<path d="M3.5 4.5a1 1 0 0 1 1-1h6.6l9.4 9.4a1.4 1.4 0 0 1 0 2l-6.1 6.1a1.4 1.4 0 0 1-2 0L3.5 11.6z"/>', f'<circle cx="8" cy="8" r="1.5" {F}/>'],
 "tarjeta": ['<rect x="2.5" y="5" width="19" height="14" rx="2"/>', '<path d="M2.5 10h19M6 15h4"/>'],
 "dinero": ['<rect x="2.5" y="6" width="19" height="12" rx="2"/>', '<circle cx="12" cy="12" r="2.6"/>', '<path d="M6 9.5v.01M18 14.5v.01"/>'],
 "regalo": ['<rect x="3.5" y="8.5" width="17" height="4" rx="1"/>', '<path d="M5 12.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-7.5M12 8.5V21"/>', '<path d="M12 8.5C10 8.5 7.5 7.6 7.5 5.8a2.2 2.2 0 0 1 4.5-.3zM12 8.5c2 0 4.5-.9 4.5-2.7a2.2 2.2 0 0 0-4.5-.3z"/>'],
 "camion": ['<path d="M2.5 6h11v10h-11z"/>', '<path d="M13.5 9.5h4l3.5 3.5v3h-7.5"/>', '<circle cx="6.5" cy="17.5" r="1.9"/>', '<circle cx="17" cy="17.5" r="1.9"/>'],
 "tienda": ['<path d="M3.5 9l1.6-5h13.8l1.6 5"/>', '<path d="M3.5 9a2.8 2.8 0 0 0 5.7 0 2.8 2.8 0 0 0 5.6 0 2.8 2.8 0 0 0 5.7 0"/>', '<path d="M5 12v8h14v-8M10 20v-4.5h4V20"/>'],
 "grafica": ['<path d="M4 20h16"/>', '<path d="M7 16v-4M12 16V7M17 16V10"/>'],
 "idea": ['<path d="M9.5 18h5M10.5 21h3"/>', '<path d="M12 3a6 6 0 0 0-3.6 10.8c.7.5 1.1 1.3 1.1 2.1v.1h5v-.1c0-.8.4-1.6 1.1-2.1A6 6 0 0 0 12 3z"/>'],
 "edificio": ['<rect x="5" y="3" width="14" height="18" rx="1"/>', '<path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2M10.5 21v-2.5h3V21"/>'],
 "casa": ['<path d="M3 11l9-7 9 7"/>', '<path d="M5 9.5V20h5v-5.5h4V20h5V9.5"/>'],
 "llave": ['<circle cx="8" cy="15" r="4"/>', '<path d="M10.9 12.1L20 3M16.5 6.5l2.2 2.2M14.3 8.7l2 2"/>'],
 "documento": ['<path d="M6 3h8.5L19 7.5V21H6z"/>', '<path d="M14 3v5h5M9 12.5h7M9 16.5h7"/>'],
 "ticket": ['<path d="M3 7h18v3.2a1.8 1.8 0 0 0 0 3.6V17H3v-3.2a1.8 1.8 0 0 0 0-3.6z"/>', '<path d="M14.5 7v2M14.5 11v2M14.5 15v2"/>'],
 # --- comida / bebida
 "cafe": ['<path d="M4.5 9h12v4.5a5 5 0 0 1-5 5h-2a5 5 0 0 1-5-5z"/>', '<path d="M16.5 10.5h1.2a2.5 2.5 0 0 1 0 5h-1.6M3.5 21h15"/>', '<path d="M8.5 3.5c-.9 1 .9 1.9 0 3M12.5 3.5c-.9 1 .9 1.9 0 3"/>'],
 "cubiertos": ['<path d="M6 3v6a2 2 0 0 0 4 0V3M8 3v18"/>', '<path d="M17 21V3c2 1.6 3 4.1 3 7.2V13h-3"/>'],
 "copa": ['<path d="M7 3h10l-.4 5a4.6 4.6 0 0 1-9.2 0z"/>', '<path d="M7.3 6.5h9.4M12 12.6V20M8.5 21h7"/>'],
 "pastel": ['<path d="M4 21h16"/>', '<path d="M5 21v-6a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v6"/>', '<path d="M5 17.4c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 5 0M12 14v-3"/>', '<path d="M12 6.3c-1 1.1-1 2.2 0 2.8 1-.6 1-1.7 0-2.8z"/>'],
 "pan": ['<path d="M3.5 15.5c0-4 3.8-7 8.5-7s8.5 3 8.5 7V18a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1z"/>', '<path d="M8 11.5l1.4 2M12 10.6l1.4 2M16 11.5l1.4 2"/>'],
 "pizza": ['<path d="M12 21L3.3 6.4C5.5 4.3 8.6 3 12 3s6.5 1.3 8.7 3.4z"/>', '<path d="M5 9.2c2-1.3 4.4-2 7-2s5 .7 7 2"/>', f'<circle cx="10" cy="11" r="1.2" {F}/>', f'<circle cx="14.2" cy="12.6" r="1.2" {F}/>', f'<circle cx="11.8" cy="16" r="1.1" {F}/>'],
 "hamburguesa": ['<path d="M4 10.5a8 6 0 0 1 16 0z"/>', '<path d="M3.5 13.5h17M4 16.5h16v1a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 17.5z"/>', '<path d="M9 7.6v.01M12 6.8v.01M15 7.6v.01"/>'],
 "helado": ['<path d="M6.4 10.5L12 22l5.6-11.5"/>', '<path d="M5.5 10.5a6.5 6.5 0 0 1 13 0z"/>', '<path d="M8.6 10.5c.6-2 2-3.4 3.9-3.8"/>'],
 "frutas": ['<path d="M12 7.5c-4-2-8 .5-8 5.5 0 4.6 3.6 8.2 6.2 7.6.7-.2 1.2-.5 1.8-.5s1.1.3 1.8.5c2.6.6 6.2-3 6.2-7.6 0-5-4-7.5-8-5.5z"/>', '<path d="M12 7.5c0-2 1-3.8 3-4.5"/>'],
 # --- servicios / belleza / salud / deporte
 "tijeras": ['<circle cx="6" cy="6.5" r="3"/>', '<circle cx="6" cy="17.5" r="3"/>', '<path d="M8.4 8.3L20 19M8.4 15.7L20 5"/>'],
 "bigote": ['<path transform="translate(12 12) scale(1.4) translate(-12 -12.4)" stroke-width="1.3" d="M12 12.2c-1.6-2.2-4.2-3.2-6.3-2-1.2.7-1.8 2-2.9 1.9.9 2.3 3.5 3.5 5.7 2.9 1.6-.4 2.8-1.3 3.5-2.8.7 1.5 1.9 2.4 3.5 2.8 2.2.6 4.8-.6 5.7-2.9-1.1.1-1.7-1.2-2.9-1.9-2.1-1.2-4.7-.2-6.3 2z"/>'],
 "poste": ['<rect x="8.5" y="5" width="7" height="14" rx="1"/>', '<path d="M7 5h10M7 19h10M12 2.5V5M12 19v2.5M8.5 10.3l7-3.4M8.5 14.6l7-3.4M8.5 18.8l7-3.4"/>'],
 "gota": ['<path d="M12 3s6 6.6 6 11.2a6 6 0 0 1-12 0C6 9.6 12 3 12 3z"/>', '<path d="M9.2 14.5a2.8 2.8 0 0 0 2.8 2.8"/>'],
 "flor": ['<path d="M9.6 5.6a2.4 2.4 0 0 1 4.8 0 2.4 2.4 0 0 1 0 4.8 2.4 2.4 0 0 1-4.8 0 2.4 2.4 0 0 1 0-4.8z"/>', '<circle cx="12" cy="8" r="1.3"/>', '<path d="M12 10.4V21M12 17.2c-2.5 0-4-1.2-4.6-3.3 2.5 0 4.1 1.2 4.6 3.3zM12 15.6c2.5 0 4-1.2 4.6-3.3-2.5 0-4.1 1.2-4.6 3.3z"/>'],
 "pesa": ['<path d="M6.5 6.5v11M17.5 6.5v11M3.5 9v6M20.5 9v6M6.5 12h11"/>'],
 "pulso": ['<path d="M3 12h4l2.2-5 3.8 10 2.2-5H21"/>'],
 "salud": ['<path d="M9.5 3.5h5v6h6v5h-6v6h-5v-6h-6v-5h6z"/>'],
 "bici": ['<circle cx="6" cy="16" r="3.5"/>', '<circle cx="18" cy="16" r="3.5"/>', '<path d="M6 16l3.8-7h5.2l3 7M9.8 9l3.2 7h-1M13.5 6h2.5"/>'],
 "pata": [f'<circle cx="8.2" cy="6.5" r="1.8"/>', '<circle cx="15.8" cy="6.5" r="1.8"/>', '<circle cx="4.8" cy="11.2" r="1.6"/>', '<circle cx="19.2" cy="11.2" r="1.6"/>', '<path d="M12 12c-3 0-5.5 3.5-5.5 5.6 0 1.5 1.2 2.4 2.7 2.4.9 0 1.8-.5 2.8-.5s1.9.5 2.8.5c1.5 0 2.7-.9 2.7-2.4 0-2.1-2.5-5.6-5.5-5.6z"/>'],
 "herramienta": ['<path d="M14.6 3.6a4.6 4.6 0 0 0-5.8 5.8L3.5 14.7a2.1 2.1 0 0 0 3 3l5.3-5.3a4.6 4.6 0 0 0 5.8-5.8l-2.7 2.7-2.6-.4-.4-2.6z"/>'],
 "brocha": ['<path d="M14 4l6 6-5 5-6-6z"/>', '<path d="M9 9l-2 2a2.5 2.5 0 0 0 0 3.5l.6.6-3.8 3.8a1.5 1.5 0 0 0 2.1 2.1l3.8-3.8.6.6a2.5 2.5 0 0 0 3.5 0l2-2"/>'],
 # --- viajes / naturaleza / hogar
 "avion": ['<path d="M12 2.5c.9 0 1.5 1 1.5 2.4V9.2l7 4.3v2l-7-2.3v4.4l2.3 1.9V21L12 20l-3.8 1v-1.5l2.3-1.9v-4.4l-7 2.3v-2l7-4.3V4.9c0-1.4.6-2.4 1.5-2.4z"/>'],
 "cama": ['<path d="M3 5v15M3 16.5h18M21 20v-6a3 3 0 0 0-3-3h-7v5.5"/>', '<circle cx="7" cy="13" r="2"/>'],
 "maleta": ['<rect x="3" y="7" width="18" height="13" rx="2"/>', '<path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M8 7v13M16 7v13"/>'],
 "montana": ['<path d="M2.5 20l6.5-11.5 4 6.5 2.3-3.3L21.5 20z"/>', '<circle cx="17.5" cy="5.5" r="2"/>'],
 "sol": ['<circle cx="12" cy="12" r="4"/>', '<path d="M12 2.5v2M12 19.5v2M4.6 4.6L6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4L6 18M18 6l1.4-1.4"/>'],
 "ola": ['<path d="M2.5 8c2 0 2-1.5 4-1.5S8.5 8 10.5 8s2-1.5 4-1.5S17 8 19 8s2-1.5 2.5-1.5"/>', '<path d="M2.5 13c2 0 2-1.5 4-1.5s2 1.5 4 1.5 2-1.5 4-1.5S17 13 19 13s2-1.5 2.5-1.5"/>', '<path d="M2.5 18c2 0 2-1.5 4-1.5s2 1.5 4 1.5 2-1.5 4-1.5S17 18 19 18s2-1.5 2.5-1.5"/>'],
 "arbol": ['<path d="M12 3l6 8h-3l4 6H5l4-6H6z"/>', '<path d="M12 17v4"/>'],
 "hoja": ['<path d="M5 19C5 10.5 10 5.2 20 4c0 9.5-5.3 15-13 15z"/>', '<path d="M5 19c3.8-4.2 7-7.2 10.2-9.6"/>'],
 "coche": ['<path d="M3.5 16.5h-.2a.8.8 0 0 1-.8-.8v-3.5l2.3-4.6A2 2 0 0 1 6.6 6.5h10.8a2 2 0 0 1 1.8 1.1l2.3 4.6v3.5a.8.8 0 0 1-.8.8h-.2"/>', '<path d="M3 12h18M9.5 16.5h5"/>', '<circle cx="7" cy="16.5" r="2"/>', '<circle cx="17" cy="16.5" r="2"/>'],
 # --- tecnologia / educacion / creativo
 "laptop": ['<rect x="4" y="5" width="16" height="11" rx="1.5"/>', '<path d="M2 19.5h20"/>'],
 "movil": ['<rect x="7" y="2.5" width="10" height="19" rx="2.2"/>', '<path d="M11 18.5h2"/>'],
 "codigo": ['<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.8 4.5l-3.6 15"/>'],
 "nube": ['<path d="M7 18.5a4.5 4.5 0 0 1-.6-9 6 6 0 0 1 11.5 1.4 3.8 3.8 0 0 1-.4 7.6z"/>'],
 "wifi": ['<path d="M2.5 9a14 14 0 0 1 19 0M5.6 12.5a9.5 9.5 0 0 1 12.8 0M8.8 16a5 5 0 0 1 6.4 0"/>', f'<circle cx="12" cy="19.3" r="1.1" {F}/>'],
 "ajustes": ['<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/>', '<circle cx="15" cy="6" r="2"/>', '<circle cx="9" cy="12" r="2"/>', '<circle cx="17" cy="18" r="2"/>'],
 "rayo": ['<path d="M13 2.5L4.5 14H11l-1 7.5L19.5 10H13z"/>'],
 "cohete": ['<path d="M12 2.5c3 2 5 5.6 5 10l-1.8 3.5H8.8L7 12.5c0-4.4 2-8 5-10z"/>', '<circle cx="12" cy="9.5" r="1.8"/>', '<path d="M7 12.2l-2.8 3 1 3.8 3.4-3M17 12.2l2.8 3-1 3.8-3.4-3M10.2 19c0 1.2.8 2 1.8 2.5.9-.5 1.8-1.3 1.8-2.5"/>'],
 "libro": ['<path d="M4 19.5V5.5A2.5 2.5 0 0 1 6.5 3H20v14H6.5A2.5 2.5 0 0 0 4 19.5 2.5 2.5 0 0 0 6.5 22H20v-5"/>', '<path d="M9 7.5h7"/>'],
 "birrete": ['<path d="M2 9.5l10-5 10 5-10 5z"/>', '<path d="M6 11.5v4.8c0 1.5 2.7 3.2 6 3.2s6-1.7 6-3.2v-4.8M22 9.5v5"/>'],
 "lapiz": ['<path d="M4 20l1.1-4.6L16 4.5a2.1 2.1 0 0 1 3 0l.5.5a2.1 2.1 0 0 1 0 3L8.6 18.9z"/>', '<path d="M14 6.5l3.5 3.5"/>'],
 "paleta": ['<path d="M12 3a9 9 0 1 0 0 18c1.1 0 1.8-.8 1.8-1.8 0-.5-.2-.9-.5-1.2-.3-.3-.5-.8-.5-1.2 0-1 .8-1.8 1.8-1.8H17a4 4 0 0 0 4-4C21 6.6 17 3 12 3z"/>', f'<circle cx="7.5" cy="11.5" r="1.2" {F}/>', f'<circle cx="10" cy="7.3" r="1.2" {F}/>', f'<circle cx="15" cy="7.3" r="1.2" {F}/>'],
 "camara": ['<path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9.5a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/>', '<circle cx="12" cy="13.3" r="3.6"/>'],
 "musica": ['<path d="M9 18V5.5l11-2V16"/>', '<circle cx="6.5" cy="18" r="2.5"/>', '<circle cx="17.5" cy="16" r="2.5"/>'],
 "microfono": ['<rect x="9" y="3" width="6" height="11" rx="3"/>', '<path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M9 21h6"/>'],
 "play": ['<circle cx="12" cy="12" r="9"/>', '<path d="M10 8.6l5.4 3.4-5.4 3.4z"/>'],
 "buscar": ['<circle cx="11" cy="11" r="7"/>', '<path d="M20 20l-4-4"/>'],
 "flecha": ['<path d="M5 12h14M13 6l6 6-6 6"/>'],
 "brillo": ['<path d="M12 3.5l1.8 5.2L19 10.5l-5.2 1.8L12 17.5l-1.8-5.2L5 10.5l5.2-1.8z"/>', '<path d="M19 3v3.5M17.2 4.8h3.6"/>'],
 # ===== 1.3: comida y bebida
 "fresa": ['<g transform="translate(12 12) scale(1.12) translate(-12 -12)"><path d="M12 7.6c3.8 0 6.5 1.7 6.5 4.6 0 4.2-3.6 8.3-6.5 8.3S5.5 16.4 5.5 12.2c0-2.9 2.7-4.6 6.5-4.6z"/>', '<path d="M8.8 7.8L7.4 5l2.9 1.1L12 3.6l1.7 2.5L16.6 5l-1.4 2.8"/>', f'<circle cx="9.6" cy="11.2" r=".7" {F}/>', f'<circle cx="12" cy="10.6" r=".7" {F}/>', f'<circle cx="14.4" cy="11.2" r=".7" {F}/>', f'<circle cx="10.8" cy="14.2" r=".7" {F}/>', f'<circle cx="13.2" cy="14.2" r=".7" {F}/>', f'<circle cx="12" cy="17.2" r=".7" {F}/></g>'],
 "limon": ['<circle cx="12" cy="12" r="8.5"/>', '<circle cx="12" cy="12" r="6"/>', '<path d="M12 6v12M6 12h12M7.8 7.8l8.4 8.4M16.2 7.8l-8.4 8.4"/>'],
 "uva": ['<g transform="translate(11.1 12.5) scale(1.12) translate(-11.1 -12.5)"><circle cx="9" cy="9.5" r="2.1"/>', '<circle cx="13.2" cy="9.5" r="2.1"/>', '<circle cx="7" cy="13.3" r="2.1"/>', '<circle cx="11.1" cy="13.3" r="2.1"/>', '<circle cx="15.2" cy="13.3" r="2.1"/>', '<circle cx="9" cy="17.1" r="2.1"/>', '<circle cx="13.2" cy="17.1" r="2.1"/>', '<path d="M11.1 7.4V3.5M11.1 5c1.2-1.3 2.9-1.7 4.4-1.2"/></g>'],
 "sandia": ['<path d="M3 9.5a9 9 0 0 0 18 0z"/>', '<path d="M5.3 9.5a6.7 6.7 0 0 0 13.4 0"/>', f'<circle cx="9" cy="12.3" r=".8" {F}/>', f'<circle cx="12" cy="13.8" r=".8" {F}/>', f'<circle cx="15" cy="12.3" r=".8" {F}/>'],
 "pescado": ['<path d="M7 12c2.2-3.3 5.2-5 8.2-5 2.6 0 4.8 1.6 6.3 5-1.5 3.4-3.7 5-6.3 5-3 0-6-1.7-8.2-5z"/>', '<path d="M7 12L2.5 8.5v7z"/>', f'<circle cx="17" cy="11" r=".9" {F}/>'],
 "pollo": ['<path d="M15 3.5a5.5 5.5 0 0 1 5.5 5.5c0 4-4 6-7.5 6l-2.8 2.8a2.1 2.1 0 1 1-2.6 2.6 2.1 2.1 0 1 1-2.6-2.6l2.8-2.8c0-3.5 2-11.5 7.2-11.5z"/>'],
 "sushi": ['<circle cx="10.5" cy="13.5" r="7"/>', '<circle cx="10.5" cy="13.5" r="3"/>', '<path d="M15.5 3l6 4.5M14 4.5l5.5 4.2"/>'],
 "cerveza": ['<path d="M5 8h10v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2z"/>', '<path d="M15 11h2.5a2 2 0 0 1 2 2v2.5a2 2 0 0 1-2 2H15M8.5 11.5v6M11.5 11.5v6"/>', '<path d="M5 8a2.5 2.5 0 0 1 2.3-3.5A3 3 0 0 1 12.6 4 2.5 2.5 0 0 1 15 8"/>'],
 "coctel": ['<path d="M4 4h16l-8 9z"/>', '<path d="M12 13v7M8.5 20.5h7M7.2 7.5h9.6M14.5 8.8L18.5 2.5"/>'],
 "te": ['<path d="M4.5 10h12v3.5a5 5 0 0 1-5 5h-2a5 5 0 0 1-5-5z"/>', '<path d="M16.5 11.5h1.2a2.3 2.3 0 0 1 0 4.6h-1.5M3.5 21h15M10.5 10V5"/>', '<rect x="9.2" y="3" width="2.6" height="2.6" rx=".4"/>'],
 "galleta": ['<circle cx="12" cy="12" r="8.5"/>', f'<circle cx="9" cy="9.2" r="1.1" {F}/>', f'<circle cx="14.6" cy="9.8" r="1.1" {F}/>', f'<circle cx="10" cy="14.6" r="1.1" {F}/>', f'<circle cx="15" cy="15" r="1.1" {F}/>'],
 "dona": ['<circle cx="12" cy="12" r="8.5"/>', '<circle cx="12" cy="12" r="3"/>', '<path d="M8 7.2l1 .8M15.6 6.9l-.7 1M17.2 13l-1 .5M7.4 14.4l.9.6M12.4 16.9v1"/>'],
 # ===== 1.3: ropa y moda
 "camiseta": ['<path d="M8 3.5L3.5 6.5l2 4 2-1V20.5h9V9.5l2 1 2-4L16 3.5a4 4 0 0 1-8 0z"/>'],
 "vestido": ['<path d="M9 3l-1 4 2 2-4.5 11.5h13L14 9l2-2-1-4"/>', '<path d="M9.5 3.5c.8.8 1.6 1.2 2.5 1.2s1.7-.4 2.5-1.2"/>'],
 "zapato": ['<path d="M3 15.5V9.8l3.5-.4 2.5 2.6h2l3 2.4 5.5 1A2.4 2.4 0 0 1 21.5 18v.5H4a1 1 0 0 1-1-1z"/>', '<path d="M3 15.6h18.4M10.3 12.3l1-1.2M12.8 14l1-1.2"/>'],
 "gafas": ['<circle cx="6.5" cy="14" r="3.5"/>', '<circle cx="17.5" cy="14" r="3.5"/>', '<path d="M10 13.5c1.3-.8 2.7-.8 4 0M3 13l1.5-5.5M21 13l-1.5-5.5"/>'],
 "diamante": ['<path d="M6.5 4h11L21 9l-9 11L3 9z"/>', '<path d="M3 9h18M9.5 4L12 9l2.5-5M7.2 9L12 20l4.8-11"/>'],
 "anillo": ['<circle cx="12" cy="14.5" r="6"/>', '<path d="M9.5 5l1-2h3l1 2L12 8.2z"/>'],
 "hueso": ['<path d="M7 9.5a2.2 2.2 0 1 0-2.6 2.5 2.2 2.2 0 1 0 2.6 2.5h10a2.2 2.2 0 1 0 2.6-2.5 2.2 2.2 0 1 0-2.6-2.5z"/>'],
 # ===== 1.3: deporte
 "balon": ['<circle cx="12" cy="12" r="9"/>', '<path d="M12 8.5l3.3 2.4-1.3 3.9h-4l-1.3-3.9zM12 8.5V3M15.3 10.9l5-1.6M14 14.8l3.2 4.3M10 14.8l-3.2 4.3M8.7 10.9l-5-1.6"/>'],
 "pelota": ['<circle cx="12" cy="12" r="9"/>', '<path d="M5.6 5.6c3.4 3.5 3.4 9.3 0 12.8M18.4 5.6c-3.4 3.5-3.4 9.3 0 12.8"/>'],
 "medalla": ['<circle cx="12" cy="15" r="5.5"/>', '<path d="M8.5 10.5L6 3h4l2 5 2-5h4l-2.5 7.5"/>', '<circle cx="12" cy="15" r="2.2"/>'],
 "cronometro": ['<circle cx="12" cy="13.5" r="7.5"/>', '<path d="M12 9.5v4l2.5 1.5M10 2.8h4M12 2.8V6M18.3 6.6l1.5-1.5"/>'],
 "bandera": ['<path d="M5 21V3.5M5 4h11.5l-2.2 4 2.2 4H5"/>'],
 # ===== 1.3: oficios y servicios
 "martillo": ['<g transform="rotate(-38 12 12)"><path d="M6.5 3.5h9a1 1 0 0 1 1 1v3a1 1 0 0 1-1 1h-9L5 6z"/><rect x="10.4" y="8.5" width="3.2" height="12.5" rx="1.6"/></g>'],
 "casco": ['<path d="M3.5 17.5h17M5 17.5v-3a7 7 0 0 1 14 0v3M10 7.6V11.5M14 7.6V11.5"/>', '<path d="M10 7.6a7 7 0 0 1 4 0"/>'],
 "regla": ['<path d="M3.5 15.5L15.5 3.5l5 5-12 12z"/>', '<path d="M7.4 11.6l1.8 1.8M9.9 9.1l1.2 1.2M12.4 6.6l1.8 1.8M14.9 4.1l1.2 1.2"/>'],
 "enchufe": ['<path d="M9 3v4M15 3v4M7 7h10v4a5 5 0 0 1-10 0zM12 16v5"/>'],
 "grifo": ['<path d="M4 11h11a3 3 0 0 1 3 3v1.5M4 8h8M8 8V5M6 5h4"/>', '<path d="M18 18.8c0 1-.7 1.8-1.5 1.8S15 19.8 15 18.8c0-.9 1.5-2.6 1.5-2.6s1.5 1.7 1.5 2.6z"/>'],
 "escoba": ['<path d="M19.5 3.5L13 10"/>', '<path d="M11 9l4 4-3.5 7.5H5L3.5 19l3-6z"/>', '<path d="M8 15.5l3 3M9.6 13l2.6 2.6"/>'],
 "maletin": ['<rect x="3" y="7.5" width="18" height="12" rx="2"/>', '<path d="M9 7.5V5.5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M3 12.5h18M11 12v2.4h2V12"/>'],
 "balanza": ['<path d="M12 3.5v17M8 20.5h8M5 7h14"/>', '<path d="M2.5 13L5 7l2.5 6M2.5 13a2.5 2.5 0 0 0 5 0M16.5 13L19 7l2.5 6M16.5 13a2.5 2.5 0 0 0 5 0"/>'],
 "diente": ['<path d="M7.5 3.5c-2.5 0-4 2-4 4.5 0 3 1.5 4.5 2 7 .5 2.5.8 5.5 2.5 5.5s1.8-2.5 2.5-4.5c.4-1 .8-1.5 1.5-1.5s1.1.5 1.5 1.5c.7 2 .8 4.5 2.5 4.5s2-3 2.5-5.5c.5-2.5 2-4 2-7 0-2.5-1.5-4.5-4-4.5-1.8 0-2.8 1-4.5 1s-2.7-1-4.5-1z"/>'],
 "pastilla": ['<path d="M10.5 3.5a4.95 4.95 0 0 1 7 7l-7 7a4.95 4.95 0 0 1-7-7z"/>', '<path d="M7.7 7.7l5.6 5.6"/>'],
 # ===== 1.3: celebraciones
 "globo": ['<path d="M12 3a6 6 0 0 1 6 6c0 4-3.5 7.5-6 7.5S6 13 6 9a6 6 0 0 1 6-6z"/>', '<path d="M11 16.5h2l-1 1.6zM12 18.1c-1 1.3 1 2.2 0 3.4"/>'],
 "fiesta": ['<path d="M3.5 20.5l5-12.5 7.5 7.5z"/>', '<path d="M14 4.5v.01M19.5 9.5v.01M17 3.5l-.5 2M20.5 6.5l-2 .5M12.8 8c1.5-1 2-2.5 1.5-4M16 11.2c1-1.5 2.5-2 4-1.5"/>'],
 "corona": ['<path d="M3.5 8l4 4 4.5-7 4.5 7 4-4-1.8 10H5.3z"/>', '<path d="M5.5 20.5h13"/>'],
 # ===== 1.3: finanzas
 "banco": ['<path d="M3 9.5L12 4l9 5.5z"/>', '<path d="M5 9.5v8M9.7 9.5v8M14.3 9.5v8M19 9.5v8M3 20.5h18M4 17.5h16"/>'],
 "monedas": ['<path d="M5 7c0-1.4 3.1-2.5 7-2.5s7 1.1 7 2.5-3.1 2.5-7 2.5S5 8.4 5 7z"/>', '<path d="M5 7v5c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V7M5 12v5c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5v-5"/>'],
 "alcancia": ['<path d="M5 11.5a7 6 0 0 1 12.3-3.9L20 6.5l-.6 3.4c.9.8 1.4 1.8 1.6 2.9l-1.8.7c-.5 1.6-1.6 2.9-3.1 3.7V20h-3v-1.6a8 8 0 0 1-3 0V20H7v-2.4c-1.2-1.4-2-3.6-2-6.1z"/>', '<path d="M10 6.8h3"/>', f'<circle cx="15.8" cy="10.6" r=".9" {F}/>'],
 "recibo": ['<path d="M6 3h12v18l-2-1.4-2 1.4-2-1.4-2 1.4-2-1.4L6 21z"/>', '<path d="M9 8h6M9 12h6M9 16h3"/>'],
 "porcentaje": ['<path d="M6 18L18 6"/>', '<circle cx="7.5" cy="7.5" r="2.5"/>', '<circle cx="16.5" cy="16.5" r="2.5"/>'],
 # ===== 1.3: transporte
 "bus": ['<rect x="4.5" y="3.5" width="15" height="15" rx="3"/>', '<path d="M4.5 11h15M8 15.2v.01M16 15.2v.01M7 18.5V21M17 18.5V21M8 6.5h8"/>'],
 "barco": ['<path d="M3.5 16.5h17l-2.5 4h-12zM12 3v13.5"/>', '<path d="M12 4l6.5 10H12zM10 7l-4.5 7H10z"/>'],
 "ancla": ['<circle cx="12" cy="5" r="2"/>', '<path d="M12 7v14M8 10.5h8M4.5 13.5c0 4.2 3.4 7.5 7.5 7.5s7.5-3.3 7.5-7.5M3 15l1.5-1.5L6 15M18 15l1.5-1.5L21 15"/>'],
 # ===== 1.3: genericos (redes, valoraciones, acciones)
 "compartir": ['<circle cx="18" cy="5" r="2.5"/>', '<circle cx="6" cy="12" r="2.5"/>', '<circle cx="18" cy="19" r="2.5"/>', '<path d="M8.2 10.8l7.6-4.6M8.2 13.2l7.6 4.6"/>'],
 "enlace": ['<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>'],
 "pulgar": ['<path d="M7 10.5v10H4a1 1 0 0 1-1-1v-8a1 1 0 0 1 1-1zM7 10.5l4-7.5a2.3 2.3 0 0 1 2.3 2.6L12.8 9h5.6a2 2 0 0 1 2 2.4l-1.5 7.5a2 2 0 0 1-2 1.6H7"/>'],
 "campana": ['<path d="M6 16v-5a6 6 0 0 1 12 0v5l1.5 2h-15z"/>', '<path d="M10 20.5a2 2 0 0 0 4 0"/>'],
 "estrella-llena": [f'<path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z" fill="currentColor"/>'],
 "comillas": [f'<path d="M5 17.5c0-4.2 1.6-7.3 5.2-9.4l.9 1.4C8.9 11.2 8.1 12.7 8.1 14.3h2.6v5.2H5zM13.3 17.5c0-4.2 1.6-7.3 5.2-9.4l.9 1.4c-2.2 1.7-3 3.2-3 4.8H19v5.2h-5.7z" {F}/>'],
 "ojo": ['<path d="M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12z"/>', '<circle cx="12" cy="12" r="3"/>'],
 "mas": ['<path d="M12 5v14M5 12h14"/>'],
}

# sinonimos (espanol e ingles) -> nombre real; el modelo a veces adivina el nombre
ALIAS = {
 "phone": "telefono", "tel": "telefono", "llamar": "telefono", "whatsapp": "chat", "mail": "correo", "email": "correo", "e-mail": "correo",
 "location": "ubicacion", "pin": "ubicacion", "map-pin": "ubicacion", "direccion": "ubicacion", "lugar": "ubicacion",
 "clock": "reloj", "time": "reloj", "horario": "reloj", "hora": "reloj", "horarios": "reloj", "calendar": "calendario", "fecha": "calendario", "agenda": "calendario", "evento": "ticket", "eventos": "ticket",
 "map": "mapa", "message": "chat", "mensaje": "chat", "comentario": "chat", "soporte": "auriculares", "support": "auriculares", "headphones": "auriculares",
 "marketing": "megafono", "megaphone": "megafono", "anuncio": "megafono", "globe": "mundo", "world": "mundo", "internacional": "mundo", "web": "mundo",
 "user": "usuario", "persona": "usuario", "perfil": "usuario", "users": "grupo", "team": "grupo", "equipo": "grupo", "clientes": "grupo", "comunidad": "grupo",
 "star": "estrella", "rating": "estrella", "favorito": "estrella", "heart": "corazon", "amor": "corazon", "like": "corazon",
 "ok": "check", "listo": "check", "verificado": "check", "shield": "escudo", "seguridad": "escudo", "seguro": "escudo", "garantia": "escudo",
 "lock": "candado", "privacidad": "candado", "trophy": "trofeo", "premio": "trofeo", "award": "trofeo", "target": "diana", "objetivo": "diana", "meta": "diana",
 "cart": "carrito", "compra": "carrito", "bag": "bolsa", "shopping": "bolsa", "tag": "etiqueta", "precio": "etiqueta", "oferta": "etiqueta", "descuento": "etiqueta",
 "card": "tarjeta", "pago": "tarjeta", "pagos": "tarjeta", "payment": "tarjeta", "money": "dinero", "cash": "dinero", "ahorro": "dinero", "gift": "regalo",
 "truck": "camion", "envio": "camion", "envios": "camion", "delivery": "camion", "shipping": "camion", "store": "tienda", "shop": "tienda", "local": "tienda",
 "chart": "grafica", "stats": "grafica", "estadisticas": "grafica", "crecimiento": "grafica", "bulb": "idea", "bombilla": "idea", "creatividad": "idea",
 "building": "edificio", "oficina": "edificio", "empresa": "edificio", "office": "edificio", "home": "casa", "house": "casa", "hogar": "casa", "inmobiliaria": "casa",
 "key": "llave", "acceso": "llave", "file": "documento", "doc": "documento", "contrato": "documento", "factura": "documento", "entrada": "ticket",
 "coffee": "cafe", "taza": "cafe", "cafeteria": "cafe", "restaurante": "cubiertos", "restaurant": "cubiertos", "comida": "cubiertos", "food": "cubiertos", "menu": "cubiertos", "utensils": "cubiertos",
 "vino": "copa", "wine": "copa", "bebida": "copa", "bar": "copa", "cake": "pastel", "torta": "pastel", "pasteleria": "pastel", "postre": "pastel", "cumpleanos": "pastel",
 "bread": "pan", "panaderia": "pan", "burger": "hamburguesa", "ice-cream": "helado", "fruta": "frutas", "manzana": "frutas", "fruit": "frutas", "saludable": "frutas",
 "scissors": "tijeras", "corte": "tijeras", "peluqueria": "tijeras", "barberia": "poste", "barber": "poste", "barbershop": "poste", "barba": "bigote", "agua": "gota", "limpieza": "gota", "water": "gota",
 "flower": "flor", "spa": "flor", "belleza": "flor", "floristeria": "flor", "gym": "pesa", "gimnasio": "pesa", "fitness": "pesa", "entrenamiento": "pesa", "dumbbell": "pesa",
 "heartbeat": "pulso", "cardio": "pulso", "health": "salud", "medico": "salud", "clinica": "salud", "medical": "salud", "bike": "bici", "bicicleta": "bici", "ciclismo": "bici",
 "mascota": "pata", "pet": "pata", "veterinaria": "pata", "perro": "pata", "tool": "herramienta", "wrench": "herramienta", "reparacion": "herramienta", "mantenimiento": "herramienta",
 "pintura": "brocha", "paint": "brocha", "plane": "avion", "vuelo": "avion", "flight": "avion", "bed": "cama", "hotel": "cama", "hospedaje": "cama", "habitacion": "cama",
 "suitcase": "maleta", "viaje": "maleta", "viajes": "maleta", "travel": "maleta", "mountain": "montana", "aventura": "montana", "naturaleza": "montana", "sun": "sol", "verano": "sol",
 "wave": "ola", "playa": "ola", "mar": "ola", "beach": "ola", "tree": "arbol", "bosque": "arbol", "leaf": "hoja", "eco": "hoja", "ecologico": "hoja", "natural": "hoja", "organico": "hoja",
 "car": "coche", "auto": "coche", "carro": "coche", "transporte": "coche", "computer": "laptop", "computadora": "laptop", "ordenador": "laptop", "mobile": "movil", "celular": "movil", "app": "movil", "smartphone": "movil",
 "code": "codigo", "programacion": "codigo", "desarrollo": "codigo", "cloud": "nube", "settings": "ajustes", "configuracion": "ajustes", "bolt": "rayo", "rapido": "rayo", "fast": "rayo", "energia": "rayo",
 "rocket": "cohete", "lanzamiento": "cohete", "startup": "cohete", "book": "libro", "lectura": "libro", "curso": "birrete", "cursos": "birrete", "educacion": "birrete", "graduacion": "birrete", "education": "birrete",
 "pencil": "lapiz", "editar": "lapiz", "escritura": "lapiz", "diseno": "paleta", "arte": "paleta", "art": "paleta", "palette": "paleta", "camera": "camara", "foto": "camara", "fotografia": "camara", "photo": "camara",
 "music": "musica", "podcast": "microfono", "mic": "microfono", "video": "play", "search": "buscar", "lupa": "buscar", "arrow": "flecha", "sparkle": "brillo", "magia": "brillo", "nuevo": "brillo",
}

# 1.3: sinonimos de los iconos nuevos (y algunos que ahora tienen un icono mejor)
ALIAS.update({
 "strawberry": "fresa", "frutilla": "fresa", "fresas": "fresa", "lemon": "limon", "lima": "limon", "citrico": "limon", "jugo": "limon", "jugos": "limon", "limonada": "limon",
 "grape": "uva", "uvas": "uva", "vinedo": "uva", "watermelon": "sandia", "patilla": "sandia", "fish": "pescado", "mariscos": "pescado", "marisqueria": "pescado", "pesca": "pescado",
 "chicken": "pollo", "alitas": "pollo", "carne": "pollo", "parrilla": "pollo", "asados": "pollo", "japones": "sushi", "japonesa": "sushi",
 "beer": "cerveza", "cerveceria": "cerveza", "cocktail": "coctel", "trago": "coctel", "tragos": "coctel", "coctel-bar": "coctel", "tea": "te", "infusion": "te",
 "cookie": "galleta", "galletas": "galleta", "donut": "dona", "donas": "dona", "rosquilla": "dona",
 "shirt": "camiseta", "tshirt": "camiseta", "ropa": "camiseta", "camisa": "camiseta", "boutique": "vestido", "dress": "vestido", "moda": "vestido",
 "shoe": "zapato", "zapatos": "zapato", "calzado": "zapato", "zapatilla": "zapato", "zapatillas": "zapato", "sneaker": "zapato",
 "glasses": "gafas", "lentes": "gafas", "optica": "gafas", "anteojos": "gafas", "diamond": "diamante", "joya": "diamante", "joyeria": "diamante", "lujo": "diamante",
 "ring": "anillo", "boda": "anillo", "bodas": "anillo", "wedding": "anillo", "compromiso": "anillo", "bone": "hueso",
 "futbol": "balon", "soccer": "balon", "football": "balon", "deporte": "balon", "deportes": "balon", "tenis": "pelota", "tennis": "pelota", "ball": "pelota",
 "medal": "medalla", "logro": "medalla", "timer": "cronometro", "rapidez": "cronometro", "flag": "bandera", "llegada": "bandera",
 "hammer": "martillo", "carpinteria": "martillo", "construccion": "casco", "obra": "casco", "helmet": "casco", "ingenieria": "casco",
 "ruler": "regla", "medidas": "regla", "arquitectura": "regla", "electricidad": "enchufe", "electricista": "enchufe", "plug": "enchufe",
 "plomeria": "grifo", "plomero": "grifo", "fontanero": "grifo", "faucet": "grifo", "limpieza": "escoba", "aseo": "escoba", "broom": "escoba",
 "abogado": "balanza", "abogados": "balanza", "legal": "balanza", "law": "balanza", "justicia": "balanza", "notaria": "balanza",
 "consultoria": "maletin", "negocios": "maletin", "briefcase": "maletin", "trabajo": "maletin", "empleo": "maletin",
 "dentista": "diente", "dental": "diente", "odontologia": "diente", "tooth": "diente", "farmacia": "pastilla", "pill": "pastilla", "medicina": "pastilla", "medicamento": "pastilla",
 "balloon": "globo", "party": "fiesta", "celebracion": "fiesta", "eventos-fiesta": "fiesta", "crown": "corona", "vip": "corona", "premium": "corona",
 "bank": "banco", "finanzas": "banco", "credito": "banco", "coins": "monedas", "ahorro": "alcancia", "savings": "alcancia", "receipt": "recibo", "factura": "recibo", "ticket-compra": "recibo",
 "percent": "porcentaje", "descuento": "porcentaje", "rebaja": "porcentaje", "autobus": "bus", "boat": "barco", "nautica": "barco", "velero": "barco", "anchor": "ancla", "marina": "ancla", "puerto": "ancla",
 "share": "compartir", "redes": "compartir", "link": "enlace", "thumbs": "pulgar", "me-gusta": "pulgar", "notificaciones": "campana", "bell": "campana", "aviso": "campana",
 "estrella-rellena": "estrella-llena", "star-filled": "estrella-llena", "quote": "comillas", "testimonio": "comillas", "cita": "comillas", "eye": "ojo", "ver": "ojo", "vista": "ojo",
 "plus": "mas", "agregar": "mas", "anadir": "mas",
})

# 1.3: categorias (la guia que lee el modelo agrupa los nombres asi)
CATEGORIAS = {
 "contacto": "telefono correo ubicacion mapa reloj calendario chat auriculares megafono mundo campana",
 "confianza": "usuario grupo estrella estrella-llena corazon check escudo candado trofeo medalla diana pulgar comillas",
 "comercio": "tienda carrito bolsa etiqueta porcentaje tarjeta dinero monedas alcancia banco recibo regalo camion grafica maletin edificio casa llave documento ticket",
 "comida": "cafe te cubiertos pan pastel galleta dona helado pizza hamburguesa pollo pescado sushi frutas fresa limon uva sandia copa cerveza coctel",
 "moda y belleza": "camiseta vestido zapato gafas diamante anillo tijeras poste bigote flor gota brocha",
 "salud y deporte": "salud pulso diente pastilla pesa balon pelota cronometro bici bandera",
 "oficios": "herramienta martillo casco regla enchufe grifo escoba balanza",
 "viajes y naturaleza": "avion cama maleta montana sol ola arbol hoja coche bus barco ancla pata hueso",
 "tecnologia y creatividad": "laptop movil codigo nube wifi ajustes rayo cohete idea libro birrete lapiz paleta camara musica microfono play",
 "fiestas": "fiesta globo corona",
 "acciones": "buscar flecha mas ojo compartir enlace brillo",
}


def sprite_svg() -> str:
    """Archivo con todos los simbolos (lo lee project_lane.py)."""
    partes = ['<svg xmlns="http://www.w3.org/2000/svg">']
    for n, els in I.items():
        partes.append('<symbol id="sn-i-%s" viewBox="0 0 24 24">%s</symbol>' % (n, "".join(els)))
    partes.append("</svg>")
    return "\n".join(partes)


if __name__ == "__main__":
    import json, sys
    malos = [a for a, n in ALIAS.items() if n not in I]
    assert not malos, malos
    open("webkit_iconos.svg", "w", encoding="utf-8").write(sprite_svg() + "\n")
    json.dump(ALIAS, open("webkit_iconos_alias.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    todos = [n for v in CATEGORIAS.values() for n in v.split()]
    assert sorted(todos) == sorted(I), (set(I) - set(todos), set(todos) - set(I))
    json.dump(CATEGORIAS, open("webkit_iconos_cat.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(I), "iconos,", len(ALIAS), "sinonimos")
