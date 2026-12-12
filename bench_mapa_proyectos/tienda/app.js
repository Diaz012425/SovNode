// Arranque: conecta filtros, lista y carrito.
const carrito = new Carrito();
const estado = { categoria: "todas", texto: "", ascendente: true };

function actualizar() {
  let lista = filtrarPorCategoria(PRODUCTOS, estado.categoria);
  lista = buscarTexto(lista, estado.texto);
  lista = ordenarPorPrecio(lista, estado.ascendente);
  renderLista(document.getElementById("lista"), lista, (id) => {
    carrito.agregar(id);
    renderCarrito(document.getElementById("carrito"), carrito);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  const sel = document.getElementById("categoria");
  for (const c of categorias()) sel.insertAdjacentHTML("beforeend", "<option>" + c + "</option>");
  sel.addEventListener("change", () => { estado.categoria = sel.value; actualizar(); });
  document.getElementById("buscar").addEventListener("input", (e) => { estado.texto = e.target.value; actualizar(); });
  document.getElementById("orden").addEventListener("click", () => { estado.ascendente = !estado.ascendente; actualizar(); });
  actualizar();
  renderCarrito(document.getElementById("carrito"), carrito);
});
