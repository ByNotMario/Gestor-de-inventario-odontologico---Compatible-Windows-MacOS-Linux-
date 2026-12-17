from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTreeWidget,
    QTreeWidgetItem, QMessageBox, QLabel, QComboBox, QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor
from services.alert_service import AlertService
from utils.config import Config


class AlertasTab(QWidget):
    def __init__(self, main_window, user_session):
        super().__init__()
        self.main_window = main_window
        self.user = user_session
        self.alert_service = AlertService()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # Panel de Tarjetas de Alerta (Semáforos)
        cards_layout = QHBoxLayout()

        self.card_crit = QFrame()
        self.card_crit.setObjectName("cardCrit")
        self.card_crit.setStyleSheet("QFrame#cardCrit { background-color: #fef2f2; border: 2px solid #fee2e2; border-radius: 12px; }")
        crit_lay = QVBoxLayout(self.card_crit)
        self.lbl_crit_title = QLabel("🔴 VENCIDOS")
        self.lbl_crit_title.setStyleSheet("font-weight: bold; color: #991b1b; font-size: 11px;")
        self.lbl_crit_val = QLabel("0")
        self.lbl_crit_val.setStyleSheet("font-size: 28px; font-weight: bold; color: #991b1b;")
        crit_lay.addWidget(self.lbl_crit_title)
        crit_lay.addWidget(self.lbl_crit_val)
        cards_layout.addWidget(self.card_crit)

        self.card_warn = QFrame()
        self.card_warn.setObjectName("cardWarn")
        self.card_warn.setStyleSheet("QFrame#cardWarn { background-color: #fffbeb; border: 2px solid #fef3c7; border-radius: 12px; }")
        warn_lay = QVBoxLayout(self.card_warn)
        self.lbl_warn_title = QLabel("🟡 BAJO STOCK")
        self.lbl_warn_title.setStyleSheet("font-weight: bold; color: #92400e; font-size: 11px;")
        self.lbl_warn_val = QLabel("0")
        self.lbl_warn_val.setStyleSheet("font-size: 28px; font-weight: bold; color: #92400e;")
        warn_lay.addWidget(self.lbl_warn_title)
        warn_lay.addWidget(self.lbl_warn_val)
        cards_layout.addWidget(self.card_warn)

        self.card_ok = QFrame()
        self.card_ok.setObjectName("cardOk")
        self.card_ok.setStyleSheet("QFrame#cardOk { background-color: #f0fdf4; border: 2px solid #dcfce7; border-radius: 12px; }")
        ok_lay = QVBoxLayout(self.card_ok)
        self.lbl_ok_title = QLabel("🟢 PERFECTO ESTADO")
        self.lbl_ok_title.setStyleSheet("font-weight: bold; color: #166534; font-size: 11px;")
        self.lbl_ok_val = QLabel("Ok")
        self.lbl_ok_val.setStyleSheet("font-size: 24px; font-weight: bold; color: #166534;")
        ok_lay.addWidget(self.lbl_ok_title)
        ok_lay.addWidget(self.lbl_ok_val)
        cards_layout.addWidget(self.card_ok)

        layout.addLayout(cards_layout)

        # Filtros e instrumental de alertas
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Filtrar Alertas por Tipo:"))

        self.cb_filter = QComboBox()
        self.cb_filter.addItems(["Todas las Alertas", "Stock Bajo", "Próximo a Vencer", "Vencidos"])
        self.cb_filter.currentTextChanged.connect(self.load_data)
        self.cb_filter.setMinimumHeight(30)
        filter_layout.addWidget(self.cb_filter)

        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Tabla de Alertas
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Tipo Alerta", "Medicamento / Insumo", "Detalle", "Estado / Nivel", "Fecha / Margen"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setFont(QFont("Segoe UI", 10))
        self.tree.setSortingEnabled(True)
        self.tree.setColumnWidth(0, 150)
        self.tree.setColumnWidth(1, 200)
        self.tree.setColumnWidth(2, 350)
        self.tree.setColumnWidth(3, 130)
        self.tree.setColumnWidth(4, 150)
        layout.addWidget(self.tree)

        # Configuración de alertas
        config_frame = QFrame()
        config_frame.setStyleSheet("border-top: 1px solid #e2e8f0; padding-top: 10px;")
        config_layout = QHBoxLayout(config_frame)

        config_layout.addWidget(QLabel("⚙️ Configuración: Días límite para alertar vencimiento cercano:"))

        self.cb_dias_umbral = QComboBox()
        self.cb_dias_umbral.addItems(["15", "30", "45", "60", "90"])
        self.cb_dias_umbral.setCurrentText(str(Config.DIAS_VENCIMIENTO_ALERTA))
        self.cb_dias_umbral.setMinimumHeight(30)
        config_layout.addWidget(self.cb_dias_umbral)

        self.btn_save_config = QPushButton("Aplicar Configuración")
        self.btn_save_config.clicked.connect(self._save_threshold_config)
        self.btn_save_config.setMinimumHeight(30)
        config_layout.addWidget(self.btn_save_config)

        config_layout.addStretch()
        layout.addWidget(config_frame)

        self.load_data()

    def load_data(self):
        self.tree.clear()

        dias_umbral = int(self.cb_dias_umbral.currentText())
        stock_alerts = self.alert_service.get_low_stock_alerts()
        exp_alerts = self.alert_service.get_expiration_alerts(dias_umbral)

        filter_type = self.cb_filter.currentText()

        num_crit = 0
        num_warn = 0

        all_alerts = stock_alerts + exp_alerts

        for alert in all_alerts:
            if alert["nivel"] == "Crítico":
                num_crit += 1
            else:
                num_warn += 1

            if filter_type == "Stock Bajo" and alert["tipo"] != "Stock Bajo":
                continue
            if filter_type == "Próximo a Vencer" and alert["tipo"] != "Próximo a Vencer":
                continue
            if filter_type == "Vencidos" and alert["tipo"] != "Vencido":
                continue

            margen_str = "N/A"
            if "dias_restantes" in alert:
                dias = alert["dias_restantes"]
                if dias < 0:
                    margen_str = f"Hace {-dias} días"
                else:
                    margen_str = f"Vence en {dias} días"
            elif alert["tipo"] == "Stock Bajo":
                margen_str = f"Stock: {alert['valor']}"

            item = QTreeWidgetItem([
                alert["tipo"],
                alert["nombre"],
                alert["detalle"],
                alert["nivel"],
                margen_str
            ])

            if alert["nivel"] == "Crítico":
                item.setForeground(3, Qt.GlobalColor.red)
                item.setFont(3, QFont("Segoe UI", 10, QFont.Weight.Bold))
            else:
                item.setForeground(3, QColor("#d97706"))
                item.setFont(3, QFont("Segoe UI", 10, QFont.Weight.Bold))

            self.tree.addTopLevelItem(item)

        self.lbl_crit_val.setText(str(num_crit))
        self.lbl_warn_val.setText(str(num_warn))

        if num_crit == 0 and num_warn == 0:
            self.lbl_ok_val.setText("Todo al día")
            self.card_ok.setVisible(True)
        else:
            self.lbl_ok_val.setText("Revisar Alertas")
            self.card_ok.setVisible(False)

    def _save_threshold_config(self):
        dias = int(self.cb_dias_umbral.currentText())
        Config.save_alert_settings(dias)
        self.load_data()
        self.main_window.refresh_all_tabs()
        QMessageBox.information(
            self,
            "Configuración Guardada",
            f"El umbral de alertas de vencimiento se ha configurado a {dias} días."
        )