# Avaluació tècnica de privacitat

## Abast i riscos

El projecte està concebut per treballar amb registres totalment sintètics. Els CSV d'expedients i de ground truth poden contenir camps identificadors, text lliure i referències a tercers; per això, una dada real introduïda accidentalment pot exposar informació tributària o permetre la identificació directa o indirecta d'una persona.

La revisió tècnica considera identificadors nacionals i fiscals, passaports, IBAN i comptes, telèfons, correus, referències cadastrals, matrícules, noms contextualitzats, adreces, coordenades, dates de naixement i indicis de salut. Es revisen totes les cel·les disponibles dels CSV d'origen i ground truth. Les files malformades i les capçaleres duplicades també es consideren en l'anàlisi local de cel·les.

## Controls implementats

- Detecció local mitjançant expressions regulars i, quan és aplicable, validació de formats i dígits de control per DNI, NIE, NIF d'entitat, IBAN i compte bancari espanyol.
- Detecció contextual de correu, telèfon, passaport, referència cadastral, matrícula, adreça, nom, data de naixement, salut i coordenades.
- Marcadors sintètics configurables per als patrons documentats, com `SYN-2026-000001`, `REG-SYN-000001`, `CONTR-SYN-0001`, `REBUT-SYN-00421`, `COMPTE-SYN-0001`, `CAD-SYN-0001` i `VEH-SYN-0001`.
- Escaneig sense enviar dades a APIs ni serveis externs. No s'ha afegit Presidio ni un model NLP; els noms i altres patrons contextuals s'identifiquen de manera limitada.
- Informes amb identificador d'expedient només si coincideix amb el patró sintètic segur; s'hi registra regla, camp, tipus i descripció redactada, mai el valor coincident ni un hash del valor.
- Coincidències de privacitat bloquejants per a la publicació i codi de sortida de CLI `3`.

## Limitacions i falsos positius/negatius

Els patrons contextuals no reconeixen de manera fiable qualsevol nom, adreça, referència indirecta o biografia singular. No hi ha NER lingüístic configurat; això és especialment rellevant en català i en textos mixtos. Un correu o telèfon sintètic pot ser marcat, mentre que una dada real amb format no previst pot no detectar-se. Els controls de dígits de control redueixen coincidències accidentals, però no determinen la titularitat ni si un identificador és operatiu.

Els marcadors sintètics són excepcions de format, no una garantia d'origen sintètic. No s'executen comprovacions automàtiques contra registres de persones conegudes, bases de dades personals o corpus externs: aquests serveis no són necessaris ni apropiats per a aquesta validació local. Una cerca sense coincidències no garanteix anonimització ni compliment del RGPD.

## Reidentificació i revisió documental

El validador no pot confirmar automàticament l'absència de vinculacions amb bases de dades personals, persones reals conegudes o combinacions singulars de fets. La procedència sintètica només es pot revisar documentalment amb el generador, la seva versió/llavor i les metadades de generació. En aquesta branca el generador i els CSV són placeholders buits: l'origen sintètic dels 800 registres no s'ha verificat aquí.

Abans de publicar, una persona responsable ha de revisar les coincidències, el codi i els metadades del generador, els textos lliures i possibles combinacions reidentificadores. Una coincidència sospitosa bloqueja la publicació fins que s'hagi investigat i documentat. No s'han d'incloure valors sensibles a incidències, logs, proves, captures o missatges de commit.

## Relació amb el marc normatiu

Els controls tècnics es plantegen com a mesures de minimització i protecció de dades des del disseny i per defecte, relacionades amb el considerant 26 i els articles 5 i 25 del RGPD. També es tenen presents la LOPDGDD, el deure de reserva de l'article 95 de la Llei general tributària, el marc de seguretat de l'Esquema Nacional de Seguretat i el Reglament europeu d'intel·ligència artificial.

La relació anterior no és una anàlisi jurídica exhaustiva: l'aplicabilitat de cada obligació depèn del context, la finalitat i els responsables del tractament. **La validació tècnica no constitueix una certificació jurídica de compliment del RGPD, la LOPDGDD, l'ENS ni cap altra norma.**