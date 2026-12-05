"""Asistente de proyecto nuevo en tres pasos.

1. Datos mínimos (identificador, nombre, ubicación, contratista).
2. Disciplina, con jerarquía visible.
3. Punto de partida: vacío o con las semillas de rubros típicos.

El asistente no escribe en la base: devuelve los datos y la ventana decide.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QRadioButton,
    QVBoxLayout,
    QWidget,
    QWizard,
    QWizardPage,
)


class AsistenteProyecto(QWizard):
    """Recoge los datos de un proyecto nuevo sin el formulario completo."""

    def __init__(
        self,
        padre: QWidget | None,
        disciplinas: list[tuple[str, str, str | None]],
        identificador_sugerido: str = "",
    ) -> None:
        super().__init__(padre)
        self.setWindowTitle("Nuevo proyecto")
        self.resize(560, 420)
        self._disciplinas = disciplinas

        self.pagina_datos = self._crear_pagina_datos(identificador_sugerido)
        self.pagina_disciplina = self._crear_pagina_disciplina()
        self.pagina_inicio = self._crear_pagina_inicio()
        self.addPage(self.pagina_datos)
        self.addPage(self.pagina_disciplina)
        self.addPage(self.pagina_inicio)

    def _crear_pagina_datos(self, identificador_sugerido: str) -> QWizardPage:
        pagina = QWizardPage(self)
        pagina.setTitle("Datos del proyecto")
        pagina.setSubTitle("Lo mínimo para identificarlo. El resto se completa después.")

        self.entrada_identificador = QLineEdit(identificador_sugerido, pagina)
        self.entrada_nombre = QLineEdit(pagina)
        self.entrada_ubicacion = QLineEdit(pagina)
        self.entrada_contratista = QLineEdit(pagina)

        formulario = QFormLayout(pagina)
        formulario.addRow("Identificador:", self.entrada_identificador)
        formulario.addRow("Nombre de la obra:", self.entrada_nombre)
        formulario.addRow("Ubicación:", self.entrada_ubicacion)
        formulario.addRow("Contratista:", self.entrada_contratista)

        pagina.registerField("identificador*", self.entrada_identificador)
        pagina.registerField("nombre*", self.entrada_nombre)
        return pagina

    def _crear_pagina_disciplina(self) -> QWizardPage:
        pagina = QWizardPage(self)
        pagina.setTitle("Disciplina")
        pagina.setSubTitle("Define qué rubros verá al insertar desde la base de precios.")

        self.combo_disciplina = QComboBox(pagina)
        for codigo, nombre, _padre in self._disciplinas:
            sangria = "    " * codigo.count(".")
            self.combo_disciplina.addItem(f"{sangria}{nombre}", codigo)

        diseño = QVBoxLayout(pagina)
        diseño.addWidget(QLabel("Disciplina principal:", pagina))
        diseño.addWidget(self.combo_disciplina)
        diseño.addWidget(
            QLabel(
                "Los rubros comunes (pozo de revisión, desalojo, excavación) se "
                "ofrecen en todas las disciplinas.",
                pagina,
            )
        )
        return pagina

    def _crear_pagina_inicio(self) -> QWizardPage:
        pagina = QWizardPage(self)
        pagina.setTitle("Punto de partida")
        pagina.setSubTitle("Puede empezar vacío o con rubros típicos cargados.")

        self.radio_vacio = QRadioButton("Proyecto vacío", pagina)
        self.radio_semillas = QRadioButton(
            "Cargar rubros típicos de la disciplina y los comunes", pagina
        )
        self.radio_vacio.setChecked(True)

        diseño = QVBoxLayout(pagina)
        diseño.addWidget(self.radio_vacio)
        diseño.addWidget(self.radio_semillas)
        diseño.addWidget(
            QLabel(
                "Las semillas son valores ilustrativos: ajústelos con su base real "
                "antes de usarlos en una oferta.",
                pagina,
            )
        )
        return pagina

    def datos(self) -> dict[str, object]:
        """Datos recogidos, listos para crear el proyecto."""
        return {
            "identificador": self.entrada_identificador.text().strip(),
            "nombre": self.entrada_nombre.text().strip(),
            "ubicacion": self.entrada_ubicacion.text().strip(),
            "contratista": self.entrada_contratista.text().strip(),
            "disciplina": self.combo_disciplina.currentData() or "CIVIL",
            "cargar_semillas": self.radio_semillas.isChecked(),
        }
