"""Regras de negócio do sistema (preço, sinal e horários livres)."""
from datetime import date

ABERTURA = 8          # RN02: abre às 08:00
ULTIMO_INICIO = 22    # RN03: última reserva começa às 22:00 e termina à meia-noite
DURACAO_HORAS = 2     # RN03: 120 minutos
PERCENTUAL_SINAL = 0.10   # RN09

# RN11 / RN13: preço por hora, igual para as duas quadras (valores fictícios)
PRECO_PROMOCIONAL = 50.0   # segunda a sexta, 08h às 16h
PRECO_NOITE = 70.0         # segunda a sexta, 16h às 00h
PRECO_FIM_DE_SEMANA = 80.0 # sábado e domingo


def preco_da_hora(dia: date, hora: int) -> float:
    """Preço de uma hora específica de um dia."""
    if dia.weekday() >= 5:            # 5 = sábado, 6 = domingo
        return PRECO_FIM_DE_SEMANA
    if ABERTURA <= hora < 16:
        return PRECO_PROMOCIONAL
    return PRECO_NOITE


def calcular_valor(dia: date, hora_inicio: int) -> float:
    """RN12: cada hora da reserva é cobrada pelo seu próprio preço."""
    return sum(preco_da_hora(dia, h) for h in range(hora_inicio, hora_inicio + DURACAO_HORAS))


def calcular_sinal(valor: float) -> float:
    return round(valor * PERCENTUAL_SINAL, 2)


def horarios_possiveis():
    return list(range(ABERTURA, ULTIMO_INICIO + 1))


def horarios_livres(inicios_ocupados):
    """Recebe os inícios das reservas ativas de uma quadra e devolve os inícios ainda livres."""
    return [h for h in horarios_possiveis()
            if all(abs(h - o) >= DURACAO_HORAS for o in inicios_ocupados)]
