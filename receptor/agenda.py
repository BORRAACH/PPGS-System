"""Horário de funcionamento e limites das reservas.

`horarios` vai de "0" (domingo) a "6", com {"abre", "fecha"} ou None no dia em
que a loja não abre. Se `fecha` é menor ou igual a `abre`, o expediente entra
pela madrugada do dia seguinte."""

from datetime import date, datetime, time, timedelta


def _expediente(horarios, dia):
    """(início, fim) do expediente que COMEÇA neste dia, ou None."""
    janela = (horarios or {}).get(str((dia.weekday() + 1) % 7))
    if not janela:
        return None
    inicio = datetime.combine(dia, time.fromisoformat(janela["abre"]))
    fim = datetime.combine(dia, time.fromisoformat(janela["fecha"]))
    return inicio, fim if fim > inicio else fim + timedelta(days=1)


def aberta(horarios, momento):
    # O de ontem também conta: pode ter entrado pela madrugada.
    for dia in (momento.date(), momento.date() - timedelta(days=1)):
        expediente = _expediente(horarios, dia)
        if expediente and expediente[0] <= momento < expediente[1]:
            return True
    return False


def problema_da_reserva(reserva, loja, agora):
    """"" quando a reserva cabe, ou um destes motivos: "cedo" (falta menos que
    a antecedência), "longe", "pessoas", "horario"."""
    limites = loja["reserva"]
    momento = datetime.combine(date.fromisoformat(reserva["dia"]), time.fromisoformat(reserva["hora"]))
    if reserva["pessoas"] > limites["pessoas"]:
        return "pessoas"
    if momento < agora + timedelta(minutes=limites["antecedenciaMin"]):
        return "cedo"
    if momento.date() > agora.date() + timedelta(days=limites["dias"]):
        return "longe"
    return "" if aberta(loja["horarios"], momento) else "horario"
