// Carrito de compras. Usa buscarProducto() de productos.js.
class Carrito {
  constructor() {
    this.items = []; // [{ id, cantidad }]
  }

  agregar(id, cantidad = 1) {
    const producto = buscarProducto(id);
    if (!producto || cantidad <= 0) return false;
    const item = this.items.find((i) => i.id === producto.id);
    if (item) {
      item.cantidad += cantidad;
    } else {
      this.items.push({ id: producto.id, cantidad: cantidad });
    }
    return true;
  }

  quitar(id) {
    this.items = this.items.filter((i) => i.id !== Number(id));
  }

  cantidadTotal() {
    return this.items.reduce((s, i) => s + i.cantidad, 0);
  }

  subtotal() {
    return this.items.reduce((s, i) => s + buscarProducto(i.id).precio * i.cantidad, 0);
  }

  total() {
    return Math.round(this.subtotal() * 100) / 100;
  }

  vaciar() {
    this.items = [];
  }
}
