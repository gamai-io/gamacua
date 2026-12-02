# Windows test run — 2.12.2026

## Šta je testirano
```
kuća (RNT, 100.125.31.122)     daemon hc-win-7, 78 komandi
server (WIN-K1RINMRQFL0)       daemon hc-1.0, 76 komandi
```

## Rezultat po čvoru

### kuća (RNT)
```
shot_meta        radi
uiatree          radi — 106 čvorova sa imenima i rect
shell            radi
windows_json     NEMA (nepoznata komanda)
ocr / ocr_fast   NEMA ("ocr nedostupan", traceback u odgovoru)
click_id, find   NEMA
wait_idle        radi (2.286 ms)
'start notepad'  → daemon ostao ZAGLAVLJEN u "busy" za sve naredne komande
```

### server (WIN-K1RINMRQFL0)
```
shot_meta         radi, ali screenshot 9 KB (prazan/black) i sha se NE mijenja
open notepad      radi ("Untitled - Notepad" u windows listi)
focus Notepad     radi (ok, title Notepad)
type …            vraća ok ("typed"), ali ekran nepromijenjen → akcija nije potvrđena
uiatree           radi — 349 čvorova
sesija            daemon je u session 2 (rdp-tcp#23, Active), ali desktop nije vidljiv
```

## Nalazi (važni za proizvod)
```
1. Windows daemon NEMA per-command timeout → jedna komanda (start notepad) zaglavi cijeli čvor.
   Nema načina da se čvor sam oporavi; potreban je ručni restart.
2. Akcije vraćaju ok:true i kada se ništa nije desilo (type u zaključanoj sesiji).
   To je TAČNO onaj problem koji gamacua treba da rješava — ali Windows daemon ga trenutno proizvodi.
3. Nema pariteta komandi: kuća (hc-win-7) nema ocr/click_id/find/windows_json koje server ima.
4. Screenshot u zaključanoj RDP sesiji je prazan (9 KB) → verifikacija nije moguća bez vidljivog desktopa.
```

## Šta to znači
```
GUI test se može uraditi samo na čvoru gdje je desktop VIDLJIV i otključan:
  · dispecer (kad je korisnik za njim; sada offline)
  · kuća (nakon restarta daemona i sa otključanim ekranom)

Na serveru/kući u ovoj sesiji: mogu se testirati perceive (shot/uiatree/shell) i receipt lanac,
ali ne i klik/type sa dokazom efekta.
```

## Popravke koje treba uraditi (u daemon, ne u gamacua)
```
P0  per-command timeout na Windows daemonu (npr. 20 s) → vrati {ok:false, err:"timeout"} i ostani živ
P0  zabraniti ok:true za type/focus kad nema promjene ekrana (vratiti changed:false)
P1  paritet komandi: dodati ocr, ocr_win, windows_json, click_id na hc-win-7
P1  watchdog koji restartuje daemon ako je "busy" duže od 60 s
```

## Kako ćemo testirati kad uslovi budu dobri
```
1. otključan dispecer (korisnik prisutan) ili kuća sa vidljivim ekranom
2. python3 /root/gamacua/demo_win.py --node <node>
   10 koraka: observe → open notepad → focus → type → verify (shot sha + uiatree value) → receipt
3. rezultat: demo/receipts.jsonl + summary.json sa changed=true za svaki korak
```
