# Descubrimiento de Nouri · Innovation Challenge

## Problema y público

El proyecto parte de una dificultad cotidiana para personas en Bolivia con poco tiempo para cocinar y hacer compras. Al decidir qué preparar, necesitan saber qué alimentos tienen, en qué cantidad y qué necesitarán durante los días siguientes. Separar estas decisiones puede provocar compras repetidas, desperdicio y pérdida de tiempo.


Cada cuenta representa un hogar. Una misma laptop puede servir a distintos titulares que cierran sesión entre usos. El acceso desde el teléfono permite consultar la lista mientras se compra.

## Propuesta de valor

Responder tres preguntas con un mismo inventario. ¿Qué puedo cocinar hoy? ¿Qué falta para mi plan? ¿Qué queda en casa después de recibir la compra?

## Ejemplo de uso

Una persona registra 300 g de arroz. Al consultar recetas, identifica dos que requieren 200 g cada una y las asigna a días diferentes. Cada una por separado tiene arroz suficiente. Al reunir el plan, Nouri detecta que faltan 100 g. La persona revisa la lista, transfiere el faltante al carrito y simula un pedido. Si recibe un envase de 500 g, la despensa pasa a 800 g. La persona descuenta lo consumido cuando cocina.


## Alcance y límites

La [versión de entrega](README.md) conecta inventario, recomendaciones, planificación, mercado y seguimiento. El consumo se registra manualmente. Los avisos de caducidad dependen de las fechas ingresadas. Los pedidos son simulados y las alertas Web Push son reales y voluntarias.

## Hipótesis de uso

La [validación funcional](VALIDATION.md) no mide ahorro de tiempo ni reducción efectiva de desperdicio. Estas preguntas permiten evaluar ambos objetivos.

| Hipótesis | Cómo contrastarla | Riesgo y respuesta propuesta |
|---|---|---|
| La coincidencia ayuda a decidir qué cocinar | Pedir que se elija una receta viable y se explique por qué otra queda al 50 % | Confundir presencia con suficiencia. Mostrar disponible y requerido por ingrediente. |
| El cálculo conjunto reduce compras innecesarias | Comparar una lista manual con la generada para el mismo plan y contar diferencias | Inventario desactualizado. Facilitar la edición y recordar el consumo manual. |
| La transferencia al carrito ahorra tiempo | Medir pasos y tiempo frente a cargar los mismos productos por separado | Repetir la acción por error. Conservar la cantidad mayor y mostrar el resultado. |
| Se entiende cuándo cambia la despensa | Preguntar por el saldo esperado al pedir y al recibir | Confundir simulación con compra real. Identificar la simulación en todo el recorrido. |
