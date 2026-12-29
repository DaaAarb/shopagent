# 0009 · Estilo de tinta y azul

- **Estado:** aceptada (sustituye el estilo "pegatina" y las fuentes de la [0008](0008-sistema-visual-y-fuentes-propias.md))
- **Fecha:** 2026-12-29

## Contexto
El estilo "pegatina" (rosa y lima, sombras duras, tarjetas inclinadas) llamaba más la atención que los productos y el chat. A partir de unos prototipos se quería un aspecto más sobrio, sin añadir funciones ni cambiar la estructura de las pantallas.

## Decisión
- **Se mantiene el sistema de la 0008:** todo el color, las formas y las fuentes salen de variables en `:root`, las fuentes se sirven desde el proyecto y la accesibilidad es parte del diseño.
- **Paleta:** tinta casi negra para la barra superior, gris claro de fondo, superficies blancas y un único color de acción, el azul. El rojo queda solo para errores.
- **Formas:** bordes finos y radios de 8 y 12 px, píldoras para filtros y estados. Solo lo que flota (el modal y los avisos) lleva sombra.
- **Estados sin colores nuevos:** se distinguen por relleno o borde (pagado, borde azul; enviado, azul; entregado, tinta; cancelado, gris y total tachado) y siempre llevan texto.
- **Fuentes:** Space Grotesk (titulares) e Inter (texto).
- **Imagen de producto:** imágenes originales generadas con IA, todas con el mismo encuadre y el fondo azul suave del tema. Se sirven como WebP desde `frontend/public/products/` y su ruta está en `Product.image_url`. Si falta alguna o no carga, se muestra un bloque azul suave con el nombre de la categoría.

## Alternativas
- **Conservar un color por categoría:** ayuda a distinguirlas de un vistazo, pero compite con el azul, que debe señalar solo lo que actúa.
- **Bordes de campo tan claros como en los prototipos:** más ligeros, pero no llegan al contraste de 3:1 que necesita un control. Se usa un gris más oscuro.

## Consecuencias
- El cambio se queda casi por completo en el CSS, el logo, las fuentes y las imágenes: las pantallas conservan su estructura.
- Las categorías ya no se reconocen por el color, solo por su nombre.
