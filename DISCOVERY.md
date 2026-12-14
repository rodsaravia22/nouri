# Descubrimiento de Nouri

## Fase 4 · Un hogar por cuenta

El modelo local compartía inventario, carrito y plan. La beta debe permitir que dos personas usen el mismo navegador por turnos sin acceder a las compras, direcciones ni planes de la otra. La primera persona en registrarse tampoco puede apropiarse de los datos originales.

El administrador necesita gestionar el catálogo y seguir ventas ficticias sin contraseñas ni acceso a las despensas. El comprador necesita ver la hora estimada y distinguir la entrega de la recepción. En una interrupción de red, la prioridad es mantener la privacidad y evitar compras duplicadas.

El alcance incluye la experiencia web instalable. Quedan fuera las tiendas nativas, pagos reales, reparto físico, verificación de buzones y sustitución masiva de iconos.

---

## Antecedentes de las fases 1 a 3

Las secciones siguientes conservan el contexto histórico. Para la beta prevalecen las indicaciones anteriores.

## Estado tras la primera fase

El hogar de demostración ya distingue los alimentos del catálogo de los envases que tiene en casa. Puede registrar existencias sueltas y abiertas y conservarlas al reiniciar. La revisión visual de la despensa fue aprobada por el responsable del proyecto. Esta aprobación no mide el ahorro de tiempo ni valida las hipótesis sobre compras o desperdicio. Las recetas recomendadas, el plan y los pedidos siguen pendientes. Consultar [resultados y límites](VALIDATION.md).

## Problema y público

El proyecto parte de una dificultad cotidiana para personas en Bolivia con poco tiempo para cocinar y hacer compras. Al decidir qué preparar, necesitan saber qué alimentos tienen, en qué cantidad y qué necesitarán durante los días siguientes. Separar estas decisiones puede provocar compras repetidas, desperdicio y pérdida de tiempo.

El primer escenario cubre a una persona que organiza la comida de un hogar de demostración. Las necesidades de varios hogares o usuarios simultáneos quedan fuera del estudio inicial.

## Propuesta de valor

Responder tres preguntas con un mismo inventario. ¿Qué puedo cocinar hoy? ¿Qué falta para mi plan? ¿Qué queda en casa después de recibir la compra?

## Recorrido propuesto

Una persona registra 300 g de arroz. Al consultar recetas, identifica dos que requieren 200 g cada una y las asigna a días diferentes. Cada una por separado tiene arroz suficiente. Al reunir el plan, Nouri detecta que faltan 100 g. La persona revisa la lista, transfiere el faltante al carrito y simula un pedido. Al confirmar la entrega, la despensa indica 400 g. La persona descuenta lo consumido cuando cocina.

## Alcance

La primera versión abarca despensa, recetas con preparación, planes de 7 o 30 días, lista calculada, mercado ilustrativo en Bs, carrito, pedido y recepción persistente. Se excluyen cuentas, cobros, entregas reales e integraciones externas obligatorias. La recomendación utiliza cantidades registradas.

## Hipótesis por validar

No se han realizado entrevistas ni pruebas de uso para esta fase. Se proponen las siguientes observaciones futuras.

| Hipótesis | Cómo contrastarla | Riesgo y respuesta propuesta |
|---|---|---|
| La coincidencia ayuda a decidir qué cocinar | Pedir que se elija una receta viable y se explique por qué otra queda al 50 % | Confundir presencia con suficiencia. Mostrar disponible y requerido por ingrediente. |
| El cálculo conjunto reduce compras innecesarias | Comparar una lista manual con la generada para el mismo plan y contar diferencias | Inventario desactualizado. Facilitar la edición y recordar el consumo manual. |
| La transferencia al carrito ahorra tiempo | Medir pasos y tiempo frente a cargar los mismos productos por separado | Repetir la acción por error. Conservar la cantidad mayor y mostrar el resultado. |
| Se entiende cuándo cambia la despensa | Preguntar por el saldo esperado al pedir y al recibir | Confundir simulación con compra real. Identificar la simulación en todo el recorrido. |

## Decisiones para revisar con el equipo

Validar si basta un plan activo, qué hacer al cambiar de periodo y cómo distinguir días ya cocinados. Confirmar las cantidades mínimas y el redondeo de los precios antes de preparar los datos de demostración.
