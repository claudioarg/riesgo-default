"""(Copied unchanged from the curvas-bonos project so that this repo stands alone.)
Cash-flow schedules of the 2020-restructured Argentine USD bonds (Globales GD and Bonares AL/AE).

Every term below was transcribed by hand from official documents (see SOURCES) and is checked in
tests. Bonds whose schedule could not be verified are NOT included (no 2046 local-law bond exists;
bonds not issued in the 2020 exchange are out of scope).

All amounts are per 100 of ORIGINAL face value. Interest is 30/360, paid on 9 Jan and 9 Jul,
accrues from 2020-09-04 on the outstanding principal. Principal is paid in equal instalments of the
outstanding balance, except the 2030 bond: 1/25 on the first date, then equal instalments.
"""
from dataclasses import dataclass
from datetime import date

SOURCES = {
    "NY": "Republic of Argentina, Prospectus Supplement (Amended and Restated) for the 2020 exchange offer, "
          "Decree 676/2020 Annex I, section 'Specific Terms of Each Series of New Bonds' (New USD 20xx Bonds), "
          "pp. S-64 to S-71. Copy hosted by Banco de la Nacion Argentina: "
          "https://www.bna.com.ar/Downloads/DECRETO676-2020-AnexoI-Suplemento_de_Prospecto_en_Ingles.pdf",
    "AR": "Ministerio de Economia, Resolucion 381/2020 (Boletin Oficial 2020-08-18), Anexo II 'Terminos y "
          "Condiciones de los Nuevos Titulos' (adopts Decree 676/2020 Anexo IV), reproduced in Biblioteca del "
          "Congreso, Legislacion Oficial Actualizada n. 137: "
          "https://bcn.gob.ar/uploads/Legislacion-Oficial-Actualizada-No-137-18-08-2020.pdf",
}

ISSUE = date(2020, 9, 4)

# (effective from, annual rate); a rate applies from its date until the next one.
RATES = {
    2029: [(ISSUE, 0.01)],
    2030: [(ISSUE, 0.00125), (date(2021, 7, 9), 0.005), (date(2023, 7, 9), 0.0075), (date(2027, 7, 9), 0.0175)],
    2035: [(ISSUE, 0.00125), (date(2021, 7, 9), 0.01125), (date(2022, 7, 9), 0.015), (date(2023, 7, 9), 0.03625),
           (date(2024, 7, 9), 0.04125), (date(2027, 7, 9), 0.0475), (date(2028, 7, 9), 0.05)],
    2038: [(ISSUE, 0.00125), (date(2021, 7, 9), 0.02), (date(2022, 7, 9), 0.03875), (date(2023, 7, 9), 0.0425),
           (date(2024, 7, 9), 0.05)],
    2041: [(ISSUE, 0.00125), (date(2021, 7, 9), 0.025), (date(2022, 7, 9), 0.035), (date(2029, 7, 9), 0.04875)],
    2046: [(ISSUE, 0.00125), (date(2021, 7, 9), 0.01125), (date(2022, 7, 9), 0.015), (date(2023, 7, 9), 0.03625),
           (date(2024, 7, 9), 0.04125), (date(2027, 7, 9), 0.04375), (date(2028, 7, 9), 0.05)],
}
MATURITY = {2029: date(2029, 7, 9), 2030: date(2030, 7, 9), 2035: date(2035, 7, 9),
            2038: date(2038, 1, 9), 2041: date(2041, 7, 9), 2046: date(2046, 7, 9)}
FIRST_AMORT = {2029: date(2025, 1, 9), 2030: date(2024, 7, 9), 2035: date(2031, 1, 9),
               2038: date(2027, 7, 9), 2041: date(2028, 1, 9), 2046: date(2025, 1, 9)}
INSTALMENTS = {2029: 10, 2030: 13, 2035: 10, 2038: 22, 2041: 28, 2046: 44}  # as stated in the sources

# ticker (ex-currency suffix) -> (year, law)
BONDS = {"GD29": (2029, "NY"), "GD30": (2030, "NY"), "GD35": (2035, "NY"), "GD38": (2038, "NY"),
         "GD41": (2041, "NY"), "GD46": (2046, "NY"),
         "AL29": (2029, "AR"), "AL30": (2030, "AR"), "AL35": (2035, "AR"), "AE38": (2038, "AR"),
         "AL41": (2041, "AR")}


@dataclass(frozen=True)
class Flow:
    day: date
    interest: float
    principal: float


def days360(d1, d2):
    """30/360 (bond basis) day count."""
    a, b = min(d1.day, 30), d2.day
    if a == 30:
        b = min(b, 30)
    return (d2.year - d1.year) * 360 + (d2.month - d1.month) * 30 + (b - a)


def _semiannual(first, last):
    out, d = [], first
    while d <= last:
        out.append(d)
        d = date(d.year + (d.month == 7), 1 if d.month == 7 else 7, 9)
    return out


def rate_on(year, day):
    return [r for start, r in RATES[year] if start <= day][-1]


def schedule(ticker):
    """Full list of Flow (all dates, per 100 original face) of a bond."""
    year, _ = BONDS[ticker]
    coupons = _semiannual(date(2021, 7, 9), MATURITY[year])
    amort_dates = _semiannual(FIRST_AMORT[year], MATURITY[year])
    assert len(amort_dates) == INSTALMENTS[year]
    outstanding, prev, flows = 100.0, ISSUE, []
    for d in coupons:
        interest = outstanding * rate_on(year, prev) * days360(prev, d) / 360
        principal = 0.0
        if d in amort_dates:
            remaining = len([a for a in amort_dates if a >= d])
            if year == 2030 and d == amort_dates[0]:
                principal = outstanding / 25
            else:
                principal = outstanding / remaining
        flows.append(Flow(d, interest, principal))
        outstanding -= principal
        prev = d
    return flows


def residual_and_accrued(ticker, settle):
    """Outstanding principal and accrued interest (per 100 original face) at the settlement date."""
    year, _ = BONDS[ticker]
    outstanding, prev = 100.0, ISSUE
    for f in schedule(ticker):
        if f.day > settle:
            break
        outstanding -= f.principal
        prev = f.day
    return outstanding, outstanding * rate_on(year, prev) * days360(prev, settle) / 360


def future_flows(ticker, settle):
    """List of (years from settlement on ACT/365, total cash flow) for flows after settle."""
    return [((f.day - settle).days / 365, f.interest + f.principal) for f in schedule(ticker) if f.day > settle]
