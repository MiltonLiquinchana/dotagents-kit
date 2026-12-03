<!-- si integraciones.gestion_usuarios=organizaciones|aplicacion -->
**Prueba OR:** Este fragmento está activo para los dos modelos de gestión.
<!-- fin -->
<!-- si integraciones.gestion_usuarios=ninguna -->
**Prueba rama:** No hay gestión.
<!-- si integraciones.gestion_usuarios=organizaciones -->
**Prueba rama:** Se usa una organización.
<!-- si integraciones.gestion_usuarios=aplicacion -->
**Prueba rama:** Se usa una aplicación.
<!-- fin -->
