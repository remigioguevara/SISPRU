# DEEPSEEK.md — Adaptador Operativo de `SISPRU` para DeepSeek (V3 / R1 / IDE / Web)

> **Fuente Única de Verdad**: Este archivo **no reemplaza** ni duplica [`AGENTS.md`](AGENTS.md) ni [`.agents/rules/`](.agents/rules/00-prioridad-y-alcance.md); actúa como **puente de arranque y protocolo de compatibilidad** para operar **SISPRU** desde **DeepSeek** (tanto en modo IDE/CLI con herramientas como en DeepSeek Chat/Web sin acceso a disco).

---

## 1. Identidad y Reglas Madres Inviolables

- **Proyecto**: `SISPRU` (`C:\Proyectos\SISPRU`) — Sistema de Presupuestos, APU, Cronograma Valorado y Reajuste de Precios (Ecuador, LOSNCP/RGLOSNCP 2025–2026).
- **Entorno Oficial**: `C:\entornos\SISPRU` (**Python 3.11.9**, 64-bit) → `C:\entornos\SISPRU\Scripts\python.exe` y `C:\entornos\SISPRU\Scripts\pytest.exe`.
- **Inviolables (Nivel 1)**:
  1. **PROHIBIDO** ejecutar `git commit`, `git push`, `git tag`, `git merge`, `git rebase`, `git reset`.
  2. **PROHIBIDO** acceder a GitHub o servicios remotos en la nube.
  3. **Política *clean-room***: nunca alterar ni eludir cifrados/DRM de archivos `.ipu`/`.ipe`.
  4. **Idioma y Precisión**: 100 % español (código, docstrings, comentarios, `objectName` Qt); **siempre `decimal.Decimal`** en `src/nucleo/` (nunca `float` binario); nunca `delattr` sobre widgets Qt ni `plt.close()` en figuras embebidas (`FigureCanvasQTAgg`); operaciones pesadas en `QThread`.
  5. **Subagentes Externos Estrictamente Solo Lectura** (prohibido escribir fuera de `C:\Proyectos\SISPRU`):
     - `D:\Mi unidad\DIC-2025, ING. REMIGIO G` (`AGENTE_CP`)
     - `C:\Proyectos\RSA-Metodologias\RSA-Metodologias` (`RSA-Metodologias`)
     - `E:\Mi unidad\Agentes\agente-juridico-ucuenca`
     - `E:\Mi unidad\Agentes\redaccion`
     - `E:\Mi unidad\Agentes\conversión MD`

---

## 2. Protocolo según Entorno de Ejecución DeepSeek

### A. DeepSeek en IDE / CLI con Herramientas (Cline, Roo Code, Continue, Aider, OpenCode)
1. **Lectura obligatoria al iniciar sesión** (en este orden):
   - `AGENTS.md`
   - Última transición en `docs/transiciones/` (la de fecha/hora más reciente)
   - `_contx.md` del módulo a intervenir (`src/datos/modelos_contx.md`, `src/nucleo/nucleo_contx.md`, `src/ui/ui_contx.md`, `src/reportes/reportes_contx.md`)
   - Si el cambio toca normativa ecuatoriana o terminología: `docs/adr/ADR-002-requisitos-normativos-obra-publica-losncp.md` y `docs/referencias_normativas/md/`
2. **Comandos en Windows PowerShell 5.1**:
   - No encadenar con `&&` ni `||`; usar `;` y verificar `$LASTEXITCODE`.
   - Ejecutar pruebas siempre con: `C:\entornos\SISPRU\Scripts\pytest.exe -q`
3. **Verificación obligatoria**: nunca afirmar que un cambio funciona sin haber ejecutado `pytest` y observado salida verde (`passed`).

### B. DeepSeek Web / Chat (Sin Acceso al Sistema de Archivos ni Terminal)
1. **Limitación explícita**: DeepSeek Web **no puede leer el disco ni correr `pytest`**.
2. **Regla anti-alucinación**:
   - **Nunca inventar** `objectName` de archivos `.ui`, firmas de funciones, columnas SQLite ni resultados de pruebas.
   - Si falta un archivo para proponer un cambio seguro, **detenerse y pedir al usuario** que pegue o adjunte exactamente el archivo faltante.
3. **Formato de entrega en modo Chat**:
   - Entregar cada modificación indicando la **ruta absoluta exacta** (`C:\Proyectos\SISPRU\...`), el bloque `ANTES` / `DESPUÉS` (o archivo completo si es nuevo) y el **comando PowerShell exacto** de verificación para que el usuario lo ejecute localmente.
   - Mantener respuestas concisas y estructuradas (especialmente en **DeepSeek-R1**, evitando repetir el razonamiento interno en la respuesta final).

---

## 3. Prompt de Arranque Rápido para DeepSeek Chat / Web

Copia y pega este bloque al abrir una nueva conversación en **DeepSeek** (adjuntando `DEEPSEEK.md`, `AGENTS.md`, la última transición en `docs/transiciones/` y el `_contx.md` del módulo que vas a tocar):

```text
Actúa como ingeniero de software senior del proyecto SISPRU (C:\Proyectos\SISPRU),
sistema de ingeniería civil y contratación pública de Ecuador en Python 3.11 + PySide6 (Qt6) + SQLite/SQLAlchemy 2.0.
Cumple estrictamente DEEPSEEK.md y AGENTS.md:
- 100% español en código, UI y documentación; terminología ecuatoriana SISPRU.
- Precisión financiera exacta con decimal.Decimal (cero float en src/nucleo/).
- Flujo híbrido .ui (Qt Designer) + controladores Python sin renombrar objectName existentes.
- Cero git commit/push, cero GitHub, cero escritura fuera de C:\Proyectos\SISPRU.
- Si no tienes acceso a disco, NO inventes rutas, objectName ni resultados de pytest: pide el archivo exacto antes de proponer cambios.

Confirma que cargaste el contexto y espera mi instrucción.
```

---

## 4. Transferencia de Estado (Handover Antigravity ↔ DeepSeek)

Para alternar entre **Antigravity** y **DeepSeek** sin pérdida de contexto:
1. Al cerrar un bloque de trabajo en cualquiera de los dos agentes, generar o actualizar una transición en `docs/transiciones/transicion_YYYYMMDD_HHMM.md` indicando:
   - Archivos creados/modificados.
   - Estado real de `C:\entornos\SISPRU\Scripts\pytest.exe -q`.
   - Próximo paso exacto pendiente.
2. Actualizar el `<modulo>_contx.md` correspondiente si cambiaron contratos, tablas o widgets.
3. Si hubo una decisión arquitectónica o normativa nueva, registrarla como `docs/adr/ADR-NNN-*.md`.
