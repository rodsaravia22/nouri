# Nouri

**Tu mercado, tu cocina, tu tiempo.**

Proyecto final universitario de Programación I para Bolivia. Nouri propone conectar la despensa de un hogar con la elección de recetas, la planificación de comidas y la compra simulada de los ingredientes faltantes.

## Estado

Fase 1 · Documentación aprobada para publicación. La implementación de la base está autorizada y pendiente de las instrucciones de diseño y programación. Aún no hay aplicación ejecutable, dependencias fijadas ni pruebas funcionales. Las instrucciones de instalación se añadirán con la primera base ejecutable.

## Equipo y responsabilidades previstas

| Integrante | Área | Rama |
|---|---|---|
| Alejandro Jimenez | Arquitectura, interfaz, navegación, inicio y despensa | feature/pantry |
| Jorge Saravia | Recetas, coincidencia, planificación y lista | feature/recipes-planner |
| Diego Toro | Mercado, carrito, pedidos y recepción | feature/market-delivery |

Cada integrante tendrá a cargo las pruebas de su módulo. La distribución describe trabajo previsto.

## Documentación

1. [Descubrimiento](DISCOVERY.md) explica el problema y las hipótesis.
2. [Especificación](SPECIFY.md) define requisitos y ejemplos verificables.
3. [Plan técnico](PLAN.md) propone contratos, datos, interfaz e integración.
4. [Tareas](TASKS.md) asigna dependencias y verificaciones.

## Tecnologías previstas

Python, Flask, Jinja2, HTML5, CSS3, JavaScript vanilla cuando sea necesario, SQLite y Pytest. Control de versiones con Git y GitHub.

## Flujo de trabajo

La versión estable vive en `main`. Los módulos se integran en `develop`. La primera rama de trabajo es `feature/pantry`. Las ramas de Jorge y Diego se crearán desde `develop` cuando la base esté integrada y cada uno comience su módulo. Se creará `release/v1.0.0` únicamente tras integrar y validar la aplicación. Consulta el [plan de integración](PLAN.md#integración).
