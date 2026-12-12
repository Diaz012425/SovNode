// Filtros y orden de la lista de productos (funciones puras).
function filtrarPorCategoria(lista, categoria) {
  if (!categoria || categoria === "todas") return lista.slice();
  return lista.filter((p) => p.categoria === categoria);
}

function buscarTexto(lista, texto) {
  const t = (texto || "").trim().toLowerCase();
  if (!t) return lista.slice();
  return lista.filter((p) => p.nombre.toLowerCase().includes(t));
}

function ordenarPorPrecio(lista, ascendente = true) {
  const copia = lista.slice();
  copia.sort((a, b) => (ascendente ? a.precio - b.precio : b.precio - a.precio));
  return copia;
}
