"""Official HNX->HOSE listing event; not proof of execution, quotes or index membership."""
from datetime import date

CUTOVER='2026-12-28'
LAST_HNX='2026-12-23'
PAUSE=('2026-12-24','2026-12-25')
VNX='https://www.vnx.vn/vi/thong-tin-tu-sgdck/VNX_QLHD/10005183'
ANNEX='https://owa.hnx.vn/ftp/PORTALNEW/HEADER_IMAGES/20261224/Phu%20luc%20so%201.pdf'
SOURCE='VNX_HNX_TRANSFER_20261228'
# HNX appendix 01, original row order, grouped by PDF page.
PAGES=(
'ADC ALT AMC AME AMV API APS ARM ATS BAB BAX BBS BCC BCF BED BKC BNA BPC BTS BTW BVS BXH C69 CAG CAN CAP CAR CCR CDN CEO CET CIA CJC CKV',
'CLH CLM CMC CMS CPC CSC CST CTB CTP CTT CX8 D11 DAD DAE DC2 DHP DHT DIH DL1 DNC DNP DP3 DS3 DST DTD DTG DTK DVM DXP EBS ECI EID EVS FID GDW GIC GKM GLT GMA GMX',
'HAD HAT HBS HCC HCT HDA HEV HGM HHC HJS HKT HLC HLD HMH HMR HOM HTC HUT HVT ICG IDC IDJ IDV INC INN IPA ITQ IVS KDM KHS KKC KMT KSD KSF KST KSV KTS L14 L18 L40',
'LAS LBE LCD LDP LHC LIG MAC MAS MBG MBS MCC MCF MCO MDC MED MEL MIC MKV MST MVB NAG NAP NBC NBP NBW NDN NDX NET NFC NHC NRC NSH NST NTH NTP NVB OCH ONE PBP PCE',
'PCH PCT PDB PEN PGN PGS PGT PHN PIA PIC PJC PLC PMB PMC PMP PMS POT PPE PPP PPS PPT PPY PRC PRE PSC PSD PSE PSI PSW PTD PTI PTS PTX PV2 PVB PVC PVG PVI PVS QHD',
'QST QTC RCL S55 S99 SAF SCG SCI SD5 SD9 SDC SDG SDN SDU SEB SED SFN SGC SGD SGH SHE SHN SHS SJ1 SJE SLS SMN SMT SPC SRA SSM STC STP SVN SZB TA9 TD6 TDT TET TFC',
'THB THD THS THT TIG TJC TKU TMB TMC TMX TNG TOT TPP TSB TTC TTH TTL TTT TV3 TV4 TVC TVD TXM UNI V12 V21 VBC VC1 VC2 VC3 VC6 VC7 VC9 VCC VCM VCS VDL VE1 VE3 VE4',
'VFS VGP VGS VHE VHL VIF VIG VIT VLA VMC VMS VNC VNF VNR VNT VSA VSM VTC VTH VTJ VTV VTZ WCS WSS X20',
)
ORDERED=tuple(s for page in PAGES for s in page.split())
CODES=frozenset(ORDERED)
if len(ORDERED)!=299 or len(CODES)!=299: raise RuntimeError('invalid transfer roster')

def max_hose_count(day):
    # Technical plausibility bound, NOT an exchange count or completeness proof.
    return 1200 if date.fromisoformat(str(day))>=date.fromisoformat(CUTOVER) else 700

def observations(target):
    """Use only for the same 14-day evidence horizon as existing SSI catalog readers.
    Later observations can supersede the event; never rewrite historical prices.
    """
    days=(target-date.fromisoformat(CUTOVER)).days
    if 0<=days<=14:
        for s in ORDERED:
            yield s,dict(symbol=s,exchange='HOSE',security_type='stock',evidence_date=CUTOVER,
                         effective_from=CUTOVER,listing_status='unknown',source=SOURCE,source_url=ANNEX,confirmation_url=VNX)
