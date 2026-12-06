"""FAO-56 daily reference ET, mm/day. Inputs in explicit SI/FAO units."""
import math

def eto(tmin,tmax,rhmin,rhmax,wind10_kmh,latitude,elevation,day,rs=None):
    vals=[tmin,tmax,rhmin,rhmax,wind10_kmh,latitude,elevation,day]
    if not all(math.isfinite(x) for x in vals): raise ValueError("Missing input")
    if not (-80<tmin<=tmax<65 and 0<=rhmin<=rhmax<=100 and wind10_kmh>=0 and abs(latitude)<66 and -500<=elevation<=9000 and 1<=day<=366): raise ValueError("Invalid input")
    t=(tmin+tmax)/2
    esat=lambda x: .6108*math.exp(17.27*x/(x+237.3))
    es=(esat(tmin)+esat(tmax))/2
    ea=(esat(tmin)*rhmax+esat(tmax)*rhmin)/200
    delta=4098*esat(t)/(t+237.3)**2
    gamma=.000665*101.3*((293-.0065*elevation)/293)**5.26
    u=wind10_kmh/3.6*4.87/math.log(67.8*10-5.42)
    phi=math.radians(latitude)
    dr=1+.033*math.cos(2*math.pi*day/365)
    dec=.409*math.sin(2*math.pi*day/365-1.39)
    ws=math.acos(-math.tan(phi)*math.tan(dec))
    ra=24*60/math.pi*.082*dr*(ws*math.sin(phi)*math.sin(dec)+math.cos(phi)*math.cos(dec)*math.sin(ws))
    rso=(.75+2e-5*elevation)*ra
    estimated=rs is None
    if estimated: rs=min(rso,.16*math.sqrt(tmax-tmin)*ra)
    if not math.isfinite(rs) or rs<0 or rso<=0: raise ValueError("Invalid radiation")
    ratio=max(.3,min(1,rs/rso))
    rnl=4.903e-9*((tmax+273.16)**4+(tmin+273.16)**4)/2*(.34-.14*math.sqrt(ea))*(1.35*ratio-.35)
    rn=.77*rs-rnl
    value=(.408*delta*rn+gamma*900/(t+273)*u*(es-ea))/(delta+gamma*(1+.34*u))
    return {"eto_mm_day":max(0,value),"radiation_source":"temperature_estimate" if estimated else "supplied","rs_mj_m2_day":rs,"rn_mj_m2_day":rn}
