# Casos de paridad

Hay diez JSON fijos por stack. Se comparan claves y fragmentos visibles con
`formulario.py visibles` y `logica.ts`, no solo resultados booleanos aislados.

Cada catálogo de prueba recibe `fragmentos.md` dentro de la ficha `proyecto.nombre`:
contiene una marca OR y tres ramas encadenadas, siempre sobre la misma opción real.
Back usa su mapa de entornos y SQL su mapa de conexiones. Como el front no tiene
mapas libres en su plantilla, `nextjs/mapa.yaml` y `nextjs/mapa.md` añaden uno sintético.
Estas extensiones se aplican solo a copias dentro de un directorio temporal.

Cada juego contiene un mapa y se evalúa con ambos fragmentos presentes, también cuando
sus condiciones los ocultan. Así los treinta casos ejercitan OR, ramas y mapas sin
cambiar `sources/` ni inventar claves del stack público del front.
