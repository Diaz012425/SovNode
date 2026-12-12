// Catalogo de la tienda (datos de ejemplo). Se carga como <script> normal: todo queda global.
const PRODUCTOS = [
  { id: 1, nombre: "Camiseta blanca", precio: 15.0, categoria: "ropa" },
  { id: 2, nombre: "Gorra negra", precio: 12.5, categoria: "accesorios" },
  { id: 3, nombre: "Zapatillas urbanas", precio: 64.9, categoria: "calzado" },
  { id: 4, nombre: "Mochila gris", precio: 39.0, categoria: "accesorios" },
  { id: 5, nombre: "Sudadera azul", precio: 42.0, categoria: "ropa" },
  { id: 6, nombre: "Calcetines (3 pares)", precio: 9.9, categoria: "ropa" },
];

function buscarProducto(id) {
  return PRODUCTOS.find((p) => p.id === Number(id)) || null;
}

function categorias() {
  return [...new Set(PRODUCTOS.map((p) => p.categoria))].sort();
}
