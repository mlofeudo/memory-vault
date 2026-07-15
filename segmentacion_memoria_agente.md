# DOCUMENTACIÓN TÉCNICA: ARQUITECTURA COGNITIVA CUATRIPARTITA v1.0

## 1. El Hipervisor (The Nexus Layer)

El Hipervisor es el kernel de ejecución del agente. Actúa como un bucle de control de tiempo real (Real-Time Control Loop) que orquesta la negociación concurrente entre el Consciente y el Subconsciente. Su responsabilidad es evitar estados de bloqueo analítico (infinite loops) y certificar el consenso basándose en la telemetría y las restricciones operativas.

## 2. Segmentación de Memoria por Capas (Biological Memory Emulation)

La memoria no es un diccionario plano; se segrega en cuatro horizontes temporales y de cómputo:

    Memoria de Proceso (Working Memory): Datos volátiles del paso actual (flags, logs de ejecución, payloads temporales). Vive estrictamente en la RAM del hilo de LangGraph.

    Memoria a Corto Plazo (Short-Term Memory - STM): Ventana de contexto conversacional reciente e interacciones inmediatas. Mapeada al estado persistente de LangGraph a través de PostgreSQL (Checkpointer).

    Memoria a Medio Plazo (Mid-Term Memory - MTM): Registro de misiones, tareas completadas en la sesión actual y estados consolidados. Sincronizada orientada a bases de datos documentales o estados persistentes estructurados.

    Memoria a Largo Plazo (Long-Term Memory - LTM): Archivo histórico, experiencias previas y base de conocimiento profunda. Conectada mediante puertos vectoriales a la base de datos Qdrant (qdrant.dragon).


## 3. Sistema de Puertos (Interfaces)

Para evitar que el cerebro dependa de librerías externas directas en sus nodos, definimos clases abstractas (o stubs de infraestructura) que simulan el comportamiento biológico.

    MemoryAdapter: Expone métodos puros commit() y recall().

    LTM (Vector Port): Conector hacia el clúster (qdrant.dragon en puerto 6333). Realiza operaciones de búsqueda semántica (búsqueda asociativa biológica).

    MTM/STM (State Checkpointer): Sincronización transaccional nativa con PostgreSQL para evitar corrupción de estado ante fallos del clúster.

