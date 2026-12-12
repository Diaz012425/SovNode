// Formato de textos y precios.
function formatearPrecio(n) {
  return "$" + Number(n || 0).toFixed(2);
}

function pluralizar(n, singular, plural) {
  return n + " " + (n === 1 ? singular : plural || singular + "s");
}
