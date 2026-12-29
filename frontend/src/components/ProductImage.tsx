import { useState } from 'react'
import type { Product } from '../services/types'
import { CATEGORY_LABELS } from '../utils/format'

interface Props {
  product: Product
  large?: boolean
}

/** Imagen del producto; si no tiene o no carga, un bloque con su categoría. */
export function ProductImage({ product, large = false }: Props) {
  const [failed, setFailed] = useState(false)
  const className = large ? 'product-image large' : 'product-image'

  // Decorativa para lectores de pantalla: el nombre del producto va siempre al lado.
  if (product.image_url && !failed) {
    return <img className={className} src={product.image_url} alt="" onError={() => setFailed(true)} />
  }
  return (
    <div className={className} aria-hidden>
      {CATEGORY_LABELS[product.category]}
    </div>
  )
}
