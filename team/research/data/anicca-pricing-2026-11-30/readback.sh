#!/usr/bin/env bash
A=/workspace/anicca-ops-main/team/scripts/ascx.sh
for s in 6762049696:yearly.b 6829088945:yearly.c 6762049888:weekly.b 6829088753:weekly.c 6769264298:monthly.b 6762320930:yearly.retention; do IFS=: read id n <<<"$s"
$A subscriptions pricing prices list --subscription-id $id --territory USA,JPN,MEX --include subscriptionPricePoint,territory --price-point-fields customerPrice --territory-fields currency --output json 2>&1 | python3 -c "
import json,sys,base64
d=json.load(sys.stdin)
inc={(i['type'],i['id']):i['attributes'] for i in d.get('included',[])}
for r in d['data']:
  pp=r['relationships']['subscriptionPricePoint']['data']['id']; tid=r['relationships']['territory']['data']['id']
  a=r['attributes']
  print('$n',tid,inc[('subscriptionPricePoints',pp)]['customerPrice'],inc[('territories',tid)]['currency'],'start='+str(a.get('startDate') or 'initial'),'preserved' if a.get('preserved') else '')"
done
