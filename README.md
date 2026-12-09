# Jeito Brasileiro · Academia de Português

Plataforma web en Django para la gestión integral de una academia de enseñanza de portugués.

## Funcionalidades principales

- **Sitio público y registro de alumnos**: catálogo de cursos y precios con inscripción en línea.
- **Portales por rol**: Administración, Docente y Alumno.
- **Gestión de precios y cursos**: niveles (A1, A2, B1, B2, C1, Conversación, CELPE-Bras), modalidades y tarifas.
- **Alumnos y docentes**: expedientes, asignación de docente/curso, cuentas de acceso y registro de clases.
- **Cobros, pagos y facturación PDF**: generación masiva de mensualidades, abonos parciales, emisión de facturas secuenciales con descarga en PDF (`reportlab`).
- **Finanzas y nómina docente**: cálculo de nómina con sincronización automática hacia gastos.

## Inicio rápido

```bash
workon idiomas
cd /home/cristian/Dev/idiomas
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py cargar_datos_prueba
python manage.py runserver
```
