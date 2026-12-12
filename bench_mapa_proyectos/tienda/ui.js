// Dibuja la lista de productos y el carrito en la pagina.
function renderLista(contenedor, lista, alAgregar) {
  contenedor.innerHTML = "";
  for (const p of lista) {
    const tarjeta = document.createElement("article");
    tarjeta.className = "tarjeta";
    tarjeta.innerHTML =
      "<h3>" + p.nombre + "</h3><p class='precio'>" + formatearPrecio(p.precio) + "</p>" +
      "<button data-id='" + p.id + "'>Agregar</button>";
    tarjeta.querySelector("button").addEventListener("click", () => alAgregar(p.id));
    contenedor.appendChild(tarjeta);
  }
}

function renderCarrito(contenedor, carrito) {
  const filas = carrito.items.map((i) => {
    const p = buscarProducto(i.id);
    return "<li>" + p.nombre + " x" + i.cantidad + " <span>" + formatearPrecio(p.precio * i.cantidad) + "</span></li>";
  });
  contenedor.innerHTML =
    "<ul>" + filas.join("") + "</ul>" +
    "<p class='total'>Total: " + formatearPrecio(carrito.total()) + " (" + pluralizar(carrito.cantidadTotal(), "articulo") + ")</p>";
}
