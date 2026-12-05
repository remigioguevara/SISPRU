"""Contenido estructurado del Centro de Ayuda de SISPRU (organizado por módulos funcionales)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TemaAyuda:
    """Nodo del árbol de documentación del Centro de Ayuda."""

    clave: str
    titulo: str
    html: str
    subtemas: list[TemaAyuda] = field(default_factory=list)


_ESTILO_BASE = """
<style>
  body { font-family: 'Segoe UI', Calibri, sans-serif; font-size: 10.5pt; color: #222; line-height: 1.5; }
  h1 { color: #1F4E78; font-size: 15pt; border-bottom: 2px solid #1F4E78; padding-bottom: 4px; }
  h2 { color: #2E75B6; font-size: 12pt; margin-top: 14px; }
  .caja { background: #F2F6FC; border-left: 4px solid #1F4E78; padding: 8px 12px; margin: 10px 0; }
  .alerta { background: #FFF8E7; border-left: 4px solid #D97706; padding: 8px 12px; margin: 10px 0; }
  .formula { background: #F8F9FA; border: 1px solid #D0D7DE; padding: 8px 12px; font-family: Consolas, monospace; font-size: 10pt; margin: 8px 0; }
  table { border-collapse: collapse; width: 100%; margin: 10px 0; }
  th { background: #1F4E78; color: white; padding: 6px; text-align: left; }
  td { border: 1px solid #CCCCCC; padding: 6px; }
  code { background: #EEF2F7; padding: 1px 4px; border-radius: 3px; font-family: Consolas, monospace; }
</style>
"""


def _doc(cuerpo: str) -> str:
    return f"<html><head>{_ESTILO_BASE}</head><body>{cuerpo}</body></html>"


TEMAS_AYUDA: list[TemaAyuda] = [
    TemaAyuda(
        clave="introduccion",
        titulo="0. Introducción y Flujo de Trabajo",
        html=_doc(
            """
            <h1>Bienvenido a SISPRU</h1>
            <p><b>SISPRU</b> (Sistema de Presupuestos y Precios Unitarios) moderniza en <b>Python 3.11 + PySide6 (Qt6) + SQLite</b>
            el flujo clásico de ingeniería civil para licitaciones, presupuestos de obra,
            cronogramas valorados y reajuste de precios bajo normativa ecuatoriana (SERCOP / INEC).</p>
            <div class="caja">
              <b>Flujo recomendado de trabajo paso a paso:</b>
              <ol>
                <li><b>Pestaña 1 — Proyectos y Procesos:</b> cree el proyecto, registre los datos del proceso y del contrato.</li>
                <li><b>Pestaña 2 — Catálogo Maestro de Precios:</b> administre bases de precios, recursos y la biblioteca de APU.</li>
                <li><b>Pestaña 3 — Cálculos Auxiliares (equipo, mano de obra y transporte):</b> obtenga el salario real por hora y los costos horarios de equipo y transporte.</li>
                <li><b>Pestaña 4 — Análisis de Precios (APU):</b> defina equipos, mano de obra, materiales y transporte para obtener el costo directo y el precio unitario de cada rubro.</li>
                <li><b>Pestaña 5 — Presupuesto de Obra:</b> organice capítulos y rubros con sus cantidades, porcentaje de costos indirectos e IVA.</li>
                <li><b>Pestaña 6 — Cronograma y Curva S:</b> asigne duraciones y precedencias a las actividades para obtener el cronograma valorado mensual y la Curva S.</li>
                <li><b>Pestaña 7 — Fórmula Polinómica y Reajuste:</b> calcule coeficientes B<sub>0</sub>..B<sub>n</sub> (verificando Σ = 1.000) y el factor de reajuste F<sub>r</sub>.</li>
                <li><b>Pestaña 8 — Índices INEC (.pro):</b> importe y consulte las series históricas oficiales de precios desde <code>Indices.pro</code>.</li>
                <li><b>Menú Reportes:</b> exporte cualquier módulo a <b>PDF</b> profesional o <b>Excel (.xlsx)</b>.</li>
              </ol>
            </div>
            <h2>Precisión Financiera Garantizada</h2>
            <p>A diferencia de hojas de cálculo con coma flotante binaria, todo el motor de cálculo de SISPRU opera con
            aritmética decimal exacta (<code>Decimal</code>) y redondeo comercial <code>ROUND_HALF_UP</code>.</p>
            """
        ),
    ),
    TemaAyuda(
        clave="apu",
        titulo="1. Bases de Precios y APU",
        html=_doc(
            """
            <h1>Análisis de Precios Unitarios (APU)</h1>
            <p>Un <b>APU</b> descompone el costo unitario de un rubro de obra (ej. 1 m³ de hormigón f'c=210 kg/cm²) en cinco grupos de recursos:</p>
            <table>
              <tr><th>Grupo</th><th>Significado</th><th>Ejemplo típico</th></tr>
              <tr><td><b>EQ</b></td><td>Equipos y maquinaria</td><td>Concretera, vibrador, retroexcavadora, herramienta menor</td></tr>
              <tr><td><b>MO</b></td><td>Mano de obra</td><td>Maestro mayor, albañil, peón, operador</td></tr>
              <tr><td><b>MAT</b></td><td>Materiales</td><td>Cemento Portland, arena, ripio, acero de refuerzo</td></tr>
              <tr><td><b>TR</b></td><td>Transporte</td><td>Acarreo de áridos o desalojo (m³·km)</td></tr>
              <tr><td><b>SUB</b></td><td>Subanálisis</td><td>Mortero o sub-rubro auxiliar compuesto</td></tr>
            </table>
            <h2>Modos de Rendimiento</h2>
            <ul>
              <li><b>DIRECTO:</b> <code>Parcial = Cantidad × Tarifa</code> (usual en materiales y transporte).</li>
              <li><b>FACTOR:</b> <code>Parcial = Cantidad × Rendimiento × Tarifa</code> (cuando el rendimiento está en horas/unidad).</li>
              <li><b>HORARIO:</b> <code>Parcial = (Cantidad / Rendimiento) × Tarifa</code> (cuando el rendimiento está en unidades/hora, ej. 2 m³/h).</li>
            </ul>
            <div class="formula">
              Costo Directo (CD) = Σ Equipo + Σ Mano de obra + Σ Materiales + Σ Transporte + Σ Subanálisis<br/>
              Costos Indirectos (CI) = CD × (% Indirectos / 100)<br/>
              Precio Unitario (PU) = CD + CI
            </div>
            """
        ),
        subtemas=[
            TemaAyuda(
                clave="apu_auxiliares",
                titulo="Cuadros Auxiliares (Equipo, Mano de Obra y Transporte)",
                html=_doc(
                    """
                    <h1>Cuadros Auxiliares de Costo</h1>
                    <h2>1. Cuadro Auxiliar de Costo Horario de Equipo</h2>
                    <p>Suma las partidas de posesión y operación: depreciación, interés/seguros, mantenimiento, combustibles, lubricantes y rodaje/llantas.</p>
                    <h2>2. Cuadro Auxiliar de Mano de Obra (Salario Real)</h2>
                    <p>Determina el <b>Salario Real por Hora</b> a partir del salario sectorial de ley más beneficios sociales
                    (aporte patronal IESS, decimotercero, decimocuarto, fondos de reserva, vacaciones y transporte) dividido para las horas laborables efectivas al mes (típico 160 h):</p>
                    <div class="formula">Salario Real Hora = (Salario Ley + Σ Beneficios Adicionales + Transporte) / Horas Laborables</div>
                    <h2>3. Cuadro Auxiliar de Transporte por Ciclo</h2>
                    <p>Calcula el rendimiento horario de volquetas o equipos de acarreo según capacidad <i>C</i>, tiempo útil por hora <i>t<sub>u</sub></i> (min),
                    tiempo fijo de carga/descarga <i>t<sub>f</sub></i> (min), distancia <i>d</i> (km), velocidad media <i>v</i> (km/h) y factor de compactación <i>f<sub>c</sub></i>:</p>
                    <div class="formula">
                      t_ciclo = t_f + (2 · d / v) · 60<br/>
                      Rendimiento = C · (t_u / t_ciclo) · f_c<br/>
                      Costo Unitario Transporte = Tarifa Horaria / Rendimiento
                    </div>
                    """
                ),
            ),
            TemaAyuda(
                clave="apu_uso_pestana",
                titulo="Cómo usar la pestaña APU",
                html=_doc(
                    """
                    <h1>Uso práctico de la Pestaña 1 (APU)</h1>
                    <ol>
                      <li>Edite el <b>Código</b>, <b>Unidad</b>, <b>Descripción</b> y porcentaje de <b>Indirectos (%)</b> en la cabecera superior.</li>
                      <li>Use <b>+ Agregar Componente</b> para añadir una fila o <b>Eliminar Seleccionado</b> para quitarla.</li>
                      <li>Cambie el <b>Grupo</b> (Equipo, Mano de obra, Materiales, Transporte, Subanálisis) y el <b>Modo Rend.</b> directamente en los desplegables de la tabla.</li>
                      <li>Al editar <i>Cantidad</i>, <i>Rendimiento</i> o <i>Tarifa</i>, el costo parcial y el <b>PRECIO UNITARIO</b> se recalculan al instante.</li>
                      <li>Exporte la ficha desde <b>Reportes → Exportar APU a PDF / Excel</b>.</li>
                    </ol>
                    """
                ),
            ),
        ],
    ),
    TemaAyuda(
        clave="presupuesto",
        titulo="2. Presupuesto de Obra y Recursos",
        html=_doc(
            """
            <h1>Presupuesto Jerárquico de Obra</h1>
            <p>Organiza la oferta en un árbol de <b>Capítulos</b>, <b>Subcapítulos</b> y <b>Rubros</b>. Cada capítulo acumula recursivamente
            el costo directo y el subtotal ofertado de sus rubros hijos.</p>
            <h2>Indirectos e IVA</h2>
            <ul>
              <li>Ajuste <b>Indirectos (%)</b> para recalcular automáticamente el <b>Precio Unitario</b> de todos los rubros: <code>PU = CD × (1 + %Ind/100)</code>.</li>
              <li>Ajuste <b>IVA (%)</b> (por defecto 15 %) para obtener el <b>Total General</b> de la oferta.</li>
            </ul>
            <h2>Desglose Consolidado de Recursos Necesarios</h2>
            <p>El motor explota todos los APU del proyecto multiplicando la cantidad presupuestada de cada rubro por la incidencia
            de cada insumo, generando el listado consolidado de materiales, mano de obra y equipos con su <b>incidencia porcentual</b> en la obra.</p>
            """
        ),
    ),
    TemaAyuda(
        clave="cronograma",
        titulo="3. Cronograma de Obra y Curva S",
        html=_doc(
            """
            <h1>Cronograma de Trabajo, Valorado y Curva S</h1>
            <p>La Pestaña 3 programa las actividades sobre un <b>Calendario Laboral</b> (excluyendo sábados, domingos y feriados configurados)
            y distribuye los montos mensualmente con cuadre exacto al 100 % del presupuesto.</p>
            <h2>Precedencias soportadas</h2>
            <table>
              <tr><th>Tipo</th><th>Nombre</th><th>Regla de programación</th></tr>
              <tr><td><b>FS</b></td><td>Fin → Inicio</td><td>La sucesora inicia el siguiente día laborable tras finalizar la predecesora (predeterminado en la grilla).</td></tr>
              <tr><td><b>SS</b></td><td>Inicio → Inicio</td><td>La sucesora inicia junto con (o tras posposición desde) el inicio de la predecesora.</td></tr>
              <tr><td><b>FF</b></td><td>Fin → Fin</td><td>Ambas actividades terminan sincronizadas según posposición.</td></tr>
              <tr><td><b>SF</b></td><td>Inicio → Fin</td><td>El fin de la sucesora depende del inicio de la predecesora.</td></tr>
            </table>
            <div class="caja">
              <b>Curva S:</b> las barras azules muestran la inversión parcial mensual (USD) y la línea roja muestra el porcentaje
              de avance acumulado (0 % → 100 %). Si existiera un enlace circular entre actividades, SISPRU lo detecta y lo reporta.
            </div>
            """
        ),
    ),
    TemaAyuda(
        clave="reajuste",
        titulo="4. Fórmula Polinómica y Planillas",
        html=_doc(
            """
            <h1>Fórmula Polinómica y Reajuste de Precios</h1>
            <p>Implementa el método oficial ecuatoriano (SERCOP / INEC) para actualizar planillas de avance de obra ante variaciones de precios.</p>
            <h2>1. Construcción de Coeficientes (B<sub>0</sub>..B<sub>n</sub>)</h2>
            <p>Cada término representa un componente principal (Mano de Obra <code>B</code>, Cemento <code>C</code>, Acero <code>D</code>,
            Equipo <code>E</code>, …, y Componentes Varios <code>X</code>). SISPRU calcula cada coeficiente a 3 decimales y absorbe
            el residuo de redondeo en el término <code>X</code> (o el mayor) garantizando exactamente:</p>
            <div class="formula">Σ Coeficientes (B + C + D + ... + X) = 1.000</div>
            <h2>2. Factor de Reajuste F<sub>r</sub> y Valor Reajustado P<sub>r</sub></h2>
            <div class="formula">
              F_r = Σ [ Coeficiente_i × (Índice_Actual_i / Índice_Base_i) ]<br/>
              P_r = P_0 × F_r<br/>
              Reajuste Neto (R) = P_r − P_0
            </div>
            <p>En la Pestaña 4 puede modificar el <b>Valor Planilla Base P<sub>0</sub></b>, los costos directos por término y los índices
            <code>I0</code> / <code>I1</code> y pulsar <b>Calcular Fórmula y Reajuste</b>.</p>
            """
        ),
    ),
    TemaAyuda(
        clave="indices",
        titulo="5. Índices INEC e Importación (.pro)",
        html=_doc(
            """
            <h1>Catálogo de Índices de Precios (INEC)</h1>
            <p>SISPRU lee directamente en modo <b>solo lectura</b> y en segundo plano (<code>QThread</code>) los archivos históricos
            <code>Indices.pro</code> del sistema legado sin necesitar Microsoft Access ni drivers de 32 bits.</p>
            <h2>Cómo importar Indices.pro</h2>
            <ol>
              <li>Vaya al menú <b>Archivo → Importar Indices.pro...</b> o abra la <b>Pestaña 5</b> y pulse <b>Importar Indices.pro...</b></li>
              <li>Seleccione su archivo <code>Indices.pro</code> (por ejemplo el de la instalación legada, con 253 índices y 25 759 valores mensuales).</li>
              <li>Espere unos segundos mientras la barra de progreso completa la migración a SQLite (<code>datos/sispru.sqlite</code>).</li>
              <li>La importación es <b>100 % idempotente</b>: si vuelve a importar el mismo archivo, no se duplican registros.</li>
              <li>Use el buscador superior para filtrar por código o descripción y seleccione cualquier fila para ver su tabla y gráfica histórica.</li>
            </ol>
            <div class="alerta">
              <b>Nota sobre archivos legados .ipu / .ipe:</b> las bases <code>.ipu</code> y <code>.ipe</code> del sistema legado utilizan cifrado
              propietario de Access ACE. Bajo política <i>clean-room</i>, SISPRU no altera ni elude cifrados ni licencias externas;
              para traer catálogos antiguos se recomienda exportarlos a Excel/CSV.
            </div>
            """
        ),
    ),
    TemaAyuda(
        clave="reportes",
        titulo="6. Reportes PDF, Excel y Atajos",
        html=_doc(
            """
            <h1>Reportes Profesionales y Atajos de Teclado</h1>
            <h2>Menú Reportes (exportación en segundo plano)</h2>
            <ul>
              <li><b>Exportar APU a PDF / Excel:</b> genera la ficha completa del rubro activo con subtotales por grupo y precio unitario.</li>
              <li><b>Exportar Presupuesto a PDF / Excel:</b> genera la tabla jerárquica por capítulos con indirectos, IVA y total general.</li>
              <li><b>Exportar Cronograma y Curva S a PDF / Excel:</b> en PDF incrusta la tabla valorada y la gráfica Curva S en alta resolución; en Excel crea las hojas <code>Actividades</code> y <code>Cronograma_Valorado</code>.</li>
            </ul>
            <h2>Atajos Rápidos</h2>
            <table>
              <tr><th>Atajo</th><th>Acción</th></tr>
              <tr><td><code>F1</code></td><td>Abrir este Centro de Ayuda (en el tema de la pestaña activa)</td></tr>
              <tr><td><code>Ctrl+I</code></td><td>Importar archivo <code>Indices.pro</code></td></tr>
              <tr><td><code>Ctrl+Q</code></td><td>Salir de SISPRU</td></tr>
            </table>
            <h2>Soporte y Arquitectura</h2>
            <p>SISPRU almacena su base local en <code>C:\\Proyectos\\SISPRU\\datos\\sispru.sqlite</code> y ejecuta bajo el entorno virtual
            dedicado <code>C:\\entornos\\SISPRU</code> (Python 3.11 + PySide6 Qt6).</p>
            """
        ),
    ),
]

MAPA_PESTANA_A_TEMA: dict[int, str] = {
    0: "introduccion",
    1: "apu",
    2: "apu_auxiliares",
    3: "apu",
    4: "presupuesto",
    5: "cronograma",
    6: "reajuste",
    7: "indices",
}
