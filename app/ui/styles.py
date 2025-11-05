"""Qt stylesheet definitions for the reTerminal prayer schedule UI."""

BASE_STYLESHEET = """
QMainWindow {
    background-color: #101522;
    background-image: radial-gradient(120% 120% at 10% 20%, rgba(63, 81, 181, 0.35), transparent),
                      radial-gradient(140% 140% at 80% 0%, rgba(33, 150, 243, 0.25), transparent),
                      radial-gradient(160% 160% at 50% 100%, rgba(13, 71, 161, 0.3), rgba(10, 15, 25, 0.95));
}

QLabel#TitleLabel {
    color: #F0F4FF;
    font-size: 28px;
    font-weight: 600;
    letter-spacing: 1px;
}

QLabel#LocationLabel {
    color: #9AA6D9;
    font-size: 16px;
}

QFrame#InfoCard {
    background-color: rgba(35, 44, 70, 0.9);
    border-radius: 16px;
    padding: 18px;
    border: 1px solid rgba(94, 112, 177, 0.35);
}

QLabel#InfoTitle {
    color: #9AA6D9;
    font-size: 14px;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.8px;
}

QLabel#InfoValue {
    color: #F7F9FF;
    font-size: 32px;
    font-weight: 600;
}

QLabel#SecondaryValue {
    color: #A6B3E6;
    font-size: 18px;
}

QTableWidget {
    background-color: rgba(19, 25, 40, 0.9);
    color: #E5EAFF;
    border: 1px solid rgba(94, 112, 177, 0.3);
    border-radius: 14px;
    font-size: 18px;
    gridline-color: rgba(94, 112, 177, 0.25);
    alternate-background-color: rgba(23, 30, 50, 0.9);
}

QHeaderView::section {
    background-color: rgba(35, 44, 70, 0.9);
    color: #AECBFA;
    border: none;
    padding: 10px;
    font-size: 16px;
    font-weight: 600;
}

QTableWidget::item {
    padding: 14px 18px;
    border: none;
}

QTableWidget::item:selected {
    background-color: rgba(82, 101, 213, 0.45);
    color: #FFFFFF;
}

QPushButton {
    background-color: #3F51B5;
    color: white;
    font-size: 16px;
    font-weight: 600;
    border-radius: 12px;
    padding: 12px 20px;
}

QPushButton:hover {
    background-color: #5265D5;
}

QPushButton:pressed {
    background-color: #314295;
}
"""
