"""Offline whole-rotation irradiation and constant-forcing thermal box.
Not an atmospheric solver or a registered AST/CLM owner.
"""
import math

DAY = 86400


def real(x, lo, hi, name):
    if type(x) not in (int, float) or not lo <= x <= hi:
        raise ValueError(name)
    return float(x)


def daily_mean(latitude_deg, declination_deg, flux_w_m2):
    """Mean direct normal-projected top-of-atmosphere flux over one rotation."""
    phi = real(latitude_deg, -90, 90, 'latitude')
    delta = real(declination_deg, -90, 90, 'declination')
    flux = real(flux_w_m2, 0, 2000, 'flux')
    p, d = math.radians(phi), math.radians(delta)
    a = math.sin(p)*math.sin(d)
    b = 0.0 if abs(phi)==90 or abs(delta)==90 else math.cos(p)*math.cos(d)
    if a >= b:
        return flux*a
    if a <= -b:
        return 0.0
    h = math.acos(-a/b)
    return max(0.0, flux*(a*h+b*math.sin(h))/math.pi)


def thermal_step(temperature_k, absorbed_w_m2, capacity_j_m2_k, duration_s):
    """Exact constant-forcing linear OLR box, explicit open-energy ledger."""
    t = real(temperature_k, 220, 340, 'temperature')
    q = real(absorbed_w_m2, 0, 2000, 'absorbed flux')
    c = real(capacity_j_m2_k, 1e6, 1e9, 'capacity')
    if type(duration_s) is not int or not 1 <= duration_s <= DAY:
        raise ValueError('duration')
    # R(T)=240+2*(T-288); positive over the stated domain.
    eq = 288+(q-240)/2
    x = 2*duration_s/c
    f = -math.expm1(-x)
    t1 = t+(eq-t)*f
    if not 220 <= t1 <= 340:
        raise ValueError('thermal trajectory outside validity domain')
    mean_t = eq+(t-eq)*(f/x)
    incoming = q*duration_s
    outgoing = (240+2*(mean_t-288))*duration_s
    stored = c*(t1-t)
    return {'start_k':t,'end_k':t1,'duration_s':duration_s,'absorbed_w_m2':q,
            'capacity_j_m2_k':c,'incoming_j_m2':incoming,'outgoing_j_m2':outgoing,
            'stored_change_j_m2':stored,'residual_j_m2':stored-incoming+outgoing}


def absorbed(latitude_deg, declination_deg, flux_w_m2, albedo):
    return daily_mean(latitude_deg,declination_deg,flux_w_m2)*(1-real(albedo,0,1,'albedo'))
