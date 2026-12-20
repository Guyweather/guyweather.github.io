"""Opt-in FAO-56 Examples 35/38 diagnostic, with explicit surface inputs."""
from math import isfinite

from crop_water import dual_root_zone_day

def _values(mapping,*keys):
    if not isinstance(mapping,dict):
        raise ValueError('Explicit dual coefficient inputs required')
    values=[mapping.get(k) for k in keys]
    if any(type(v) not in (float,int) or not isfinite(v) or v<0 for v in values):
        raise ValueError('Invalid or missing dual coefficient input')
    return values


class EarlyWetting:
    """State belongs to one field, one dated sequence. No capillary rise."""
    def __init__(self,config):
        self.tew,self.rew,self.de,self.fw,self.step=_values(
            config,'tew_mm','rew_mm','initial_surface_depletion_mm',
            'initial_wetted_fraction','refill_increment_mm')
        if not (self.rew<self.tew and self.de<=self.tew and 0<self.fw<=1):
            raise ValueError('Invalid surface layer')
        if config.get('wetting_time')!='early':
            raise ValueError('Only early wetting is supported')

    def advance(self,row,prior,rain,capacity,efficiency):
        eto,taw,p,capillary,kcb,kcmax,exposed,fw_irrigation=_values(
            row,'eto','taw','p','capillary','kcb','kcmax','exposed_fraction','irrigation_wetted_fraction')
        if capillary!=0 or not (0<exposed<=1 and 0<fw_irrigation<=1 and kcmax>=kcb+.05-1e-12):
            raise ValueError('Unsupported flux or coefficient range')
        # The benchmark tests RAW at dawn. Account for admitted rain before refill.
        due=prior>=p*taw
        request=max(0.,prior-rain) if due else 0.
        if self.step:
            request=round(request/self.step)*self.step
        prescribed='observed_net_mm' in row
        if prescribed:
            request,=_values(row,'observed_net_mm')
            if request>capacity*efficiency+1e-10:
                raise ValueError('Recorded application exceeds supported capacity')
        gross=min(request/efficiency,capacity)
        net=gross*efficiency
        # No mixed wetting approximation for simultaneous partial irrigation and rain.
        if rain and net and fw_irrigation!=1:
            raise ValueError('Mixed wetting requires additional spatial information')
        if rain and type(row.get('significant_rain')) is not bool:
            raise ValueError('Declare whether admitted rain wets the whole surface')
        fw=1. if rain and row['significant_rain'] else fw_irrigation if net else self.fw
        few=min(exposed,fw)
        wetted=rain+net/fw
        start=max(0.,self.de-wetted)
        surface_dp=max(0.,wetted-self.de)
        kr=min(1.,(self.tew-start)/(self.tew-self.rew))
        demand_ke=min(kr*(kcmax-kcb),few*kcmax)
        # Surface depletion is local to the exposed wetted fraction. Apply
        # its field-average water limit to both layers before updating state.
        available=(self.tew-start)*few
        limited=demand_ke*eto>available
        ke=available/eto if limited else demand_ke
        evaporation=ke*eto
        end=self.tew if limited else min(self.tew,start+evaporation/few)
        b=dual_root_zone_day(eto=eto,kcb=kcb,ke=ke,taw=taw,p=p,depletion=prior,
                             rain_net=rain,irrigation_net=net)
        self.de,self.fw=end,fw
        return dict(method='dual_early',diagnostic_only=True,publication_allowed=False,
                    applied_observation=prescribed,threshold_at_dawn=due,
                    net_irrigation_mm=net,gross_irrigation_mm=gross,
                    evaporation_limited=limited,soil_evaporation_mm=evaporation,
                    exposed_wetted_fraction=few,
                    surface_depletion_mm=end,surface_drainage_mm=surface_dp,
                    wetted_fraction=fw,kr=kr,kcb=kcb,ke=ke,kc=b['kc'],
                    after_wetting_mm=b['start'],stress_coefficient=b['ks'],
                    actual_etc=b['etc'],deep_percolation=b['dp'],depletion=b['end'],
                    readily_available_water=p*taw,threshold_exceeded=b['end']>p*taw,
                    reason=('observed application' if prescribed else 'dawn refill' if gross
                            else 'capacity unavailable' if request else 'no dawn refill'))

