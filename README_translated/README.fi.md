<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../documentation_images/maptasker_logo_dark.png">
    <img src="../documentation_images/maptasker_logo_light.png" alt="MapTasker">
  </picture>
</p>

<div align="center">

![PyPI](https://img.shields.io/pypi/v/maptasker)
![PyPI - Lataukset](https://img.shields.io/pypi/dm/maptasker?color=green&label=downloads)
![Lataukset](https://static.pepy.tech/personalized-badge/maptasker?period=total&units=international_system&left_color=grey&right_color=green&left_text=downloads)
![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fmctinker%2FMap-Tasker%2Frefs%2Fheads%2FMaster%2Fpyproject.toml)
![PyPI - Lisenssi](https://img.shields.io/pypi/l/maptasker)
![](https://tokei.rs/b1/github/mctinker/Map-Tasker)
[![Sourcery](https://img.shields.io/badge/Sourcery-enabled-brightgreen)](https://sourcery.ai)
[![Koodityyli: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![pytest](https://img.shields.io/badge/tested%20with-pytest-blue?logo=pytest)](https://docs.pytest.org/)
[!["Osta minulle kahvia"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)

</div>

<p align="center">
  <b>Read this in:</b>
  <a href="../README.md">English</a> •
  <a href="README.zh-CN.md">简体中文</a> •
  <a href="README.es.md">Español</a> •
  <a href="README.hi.md">हिन्दी</a> •
  <a href="README.fr.md">Français</a> •
  <a href="README.ar.md">العربية</a> •
  <a href="README.de.md">Deutsch</a> •
  <a href="README.da.md">Dansk</a> •
  <a href="README.fi.md">Suomi</a> •
  <a href="README.ru.md">Русский</a> •
  <a href="README.ko.md">한국어</a> •
  <a href="README.ja.md">日本語</a>
</p>

---

# MapTasker

> Tämä käännös on luotu automaattisesti. Mahdollisten ristiriitojen tapauksessa alkuperäinen [englanninkielinen README](../README.md) on määräävä.

Näytä, muokkaa ja analysoi Tasker-projektisi, -profiilisi, -tehtäväsi ja -kohtauksesi työpöytäselaimessa (macOS, Windows 11 tai Linux) käyttämällä Taskerin varmuuskopiota tai vietyä XML-tiedostoa.

Konfiguraatiokartta (Configuration Map)...
![MapTaskerin konfiguraatiokartta: project, sen profiles ja tasks värikoodattuna sisennettynä kaaviona, jossa jokaisen taskin numeroidut actions ja niiden asetukset on lueteltu alla](../documentation_images/intro.png)

Kaaviokartta (Diagram Map)...
![MapTaskerin kaaviokartta: project ja sen profiles piirretty laatikoina, niiden tasks alapuolella, ja viivat osoittavat, mikä task kutsuu mitä, yksi kutsupolku korostettuna](../documentation_images/Introd.png)

[[Lisää esimerkkejä]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

Tämä on [Tasker](https://tasker.joaoapps.com/)-sovellusta täydentävä ohjelma, joka on tarkoitettu käytettäväksi verkkoselaimessa (katso [huomautus 1](#1)).

Huomasin, että Tasker-projectini/-profileni/-taskini/-scenet olivat muuttuneet hallitsemattomiksi, ja puhelimeni näyttö oli liian pieni niiden selaamiseen. Niin kirjoitin Python-ohjelman, joka luo verkkoselaimeeni täydellisen kartan koko konfiguraatiostani sen Tasker-varmuuskopio-XML-tiedoston pohjalta, jonka olin tallentanut paikalliselle työpöytäasemalleni.

Ajan myötä olen kehittänyt karttaa lisäämällä monia ominaisuuksia, mukaan lukien mahdollisuuden muokata Tasker-objekteja ja saada syvällinen analyysi Tasker-konfiguraatiosta.

Taskerin varmuuskopio tai muu Taskerin viety XML voidaan joko latata manuaalisesti PC-/Mac-/Linux-/pilvilevylle, tai tämä ohjelma voi hakea sen suoraan Android-laitteestasi (katso [huomautus 2](#2)).

## Ominaisuudet

### Näytä määrityksesi

- Valitse haluamasi yksityiskohtaisuustaso ulostulolle, alkaen yleiskatsauksesta ja päättyen erittäin yksityiskohtaiseen kuvaan määrityksestäsi.
- Näytä vain yksi projekti, profiili, tehtävä tai näkymä... tai koko XML-konfiguraatio.
- Sisällytä/poista profiilin ja tehtävän ehdot: tilat, tapahtumat jne.
- Voit joko suoratoistaa kaiken tai muotoilla tulosteen siistimmäksi kohdistamalla kaikki kentät.
- Näytä koko Tasker-kokoonpanosi kaavio sekä tehtävien työnkulku.
- Muuta ulkoasua: valitse joko 'vaalea' tai 'tumma' teema, suosikkifonttisi sekä eri osien värit.
- Korosta projekti-, profiili- ja tehtävänimiä käyttämällä kursivointia, lihavointia, taustaväriä ja/tai alleviivausta.
- Lisää TaskerNet-kuvaukset ja/tai Tasker-asetukset.
- Monimutkaisissa kokoonpanoissa voit halutessasi sisällyttää pikayhteyslinkkien sanaston, joka viittaa projekteihisi, profiileihisi, tehtäviisi ja näkymiisi.
- Parannettu haku ja jäsennelty Etsi ja korvaa -toiminto.
- Lisää muistiinpanoja ja tunnisteita projekteihisi, profiileihisi, tehtäviisi ja näkymiisi.
- Määritä, milloin jokin tapahtuma käynnistyy, tietyn ehdon (tilan tai tapahtuman) perusteella.

### Muokkaa ja päivitä

- Lisää ja muokkaa projekteja, profiileja, tehtäviä ja näkymiä.
- Tuo Tasker-objekti toisesta XML-tiedostosta ja kaikki sen riippuvuudet.
- Muunna vanha Scene-kokoonpano Scenes V2 -luonnokseksi.
- Hallitse globaaleja muuttujia: näe, missä ne on määritetty ja mistä niitä käytetään, nimeä ne uudelleen kaikkialla, muuta niiden arvoa ja lähetä ne puhelimeesi.
- Kerää kaikki käyttäjän näkemät tekstit (Flash-, Notify-, Say-ilmoitukset, valintaikkunat, kohteiden nimet) taulukkomuotoon, jotta niitä voidaan kääntää tai muokata, ja aseta muokatut tekstit takaisin.
- Käytä nimeämis- ja rakenneohjeita ja jaa suuri projekti pienempiin osiin.
- Projektien riippuvuudet: tarkastele, mitkä projektit käyttävät muiden projektien sisältämiä tehtäviä, näkymiä ja globaaleja muuttujia, ja mitkä niistä voidaan jakaa vain yhdessä.

### Analysoi ja tarkista

- Analysoi Tasker-XML-tiedoston kunto ja tutki lukuisat muuttujat koko kokoonpanossa.
- Etsi tehtävät, joissa on liian monta toimintoa, ja jotka kannattaisi mahdollisesti jakaa useampaan tehtävään. Etsi myös tehtävät, jotka ovat lähes identtisiä toistensa kanssa.
- Yhteensopivuuden tarkistus: Tarkista, mitkä toiminnot, tapahtumat ja tilat, joita kokoonpanosi käyttää, ovat peräisin uudemmasta Tasker-versiosta kuin kohdeversiosi, ja missä niitä kaikkia käytetään.
- Puuttuvat resurssit: etsi tiedostot, kansiot, kuvat, äänet, kohtaukset ja sovellukset, joihin Tasker-tehtäväsi viittaavat, mutta joita ei ole puhelimessasi.
- Luo luettelo kaikista Taskerin käyttämistä ulkoisista resursseista ja kaikesta, mitä siihen tulee ulkopuolelta.
- Lisäosien käytöstä luopumisen opas: Etsi Taskerin nykyään itse suorittamat käyttämäsi lisäosat, selvitä mitkä sisäänrakennetut ominaisuudet korvaavat ne ja missä lisäosia käytetään.
- Uuden puhelimen tarkistuslista: kaikki asennettavat, myönnettävät, syötettävät ja käytettävät asetukset uudessa puhelimessa, verrattuna jo määritettyyn puhelimeesi, edistymisesi tallentaen.
- AI-analyysi - Valitse analysoitava kohde (projekti, profiili, tehtävä tai näkymä) ja käytä analyysiin joko palvelinpohjaista ChatGPT/Claude/Gemini-mallia tai paikallisesti asennettua Llama-mallia (Ollaman kautta).
- Vertaa XML-tiedostoa ladattuun XML-tiedostoon, listaa muutokset tietystä päivämäärästä lähtien ja suorita trendianalyysi nähdäksesi, onko koodisi parantunut (vai ei).
- Käy läpi Taskin logiikka vaihe vaiheelta ja vertaa eri suorituskertoja.
- Selvitä, mikä kuluttaa akkua eniten.

### Työskentele Android-laitteesi kanssa

- Käytä vietyä XML-tiedostoa tai hae XML-tiedosto suoraan Android-laitteestasi konfiguraation määrittämistä varten.
- Lähetä projektit, profiilit, tehtävät ja näkymät takaisin Taskeriin Android-laitteellasi.
- Käynnistä reaaliaikainen valvonta Android-laitteessa, jotta näet, mitkä profiilit ja tehtävät käynnistyvät.
- Tarkista TaskerNetistä projektien, profiilien ja tehtävien päivitykset ja asenna ne, jos niitä on saatavilla.
- Jos käytössäsi on Tasker-versio 6.8.1 beta tai uudempi, voit yhdistää tämän tietokoneen puhelimeesi, jolloin Taskerin paikallinen ohjaus (MCP) toimii. Tällöin voit käyttää sen toimintoja konsolista, joka kysyy käyttäjältä vahvistuksen ennen kuin tehdään muutoksia puhelimeen.

### Tee se haluamallasi

- Komentorivikäyttöliittymä tai graafinen käyttöliittymä. Myös tarkistukset, vertailut, muutosten seuranta, trendianalyysi ja vienti voidaan suorittaa ilman ikkunaa, esimerkiksi päivittäisenä tarkistuksena (katso [Raportit komentoriviltä](#reports-from-the-command-line)).
- Tallenna ja palauta suoritusaikaiset asetukset.
- Uusien versioiden automaattinen etsiminen ja valinnainen asennus.
- Kopioi vianmääritystiedot. Valitsemalla tämän vaihtoehdon kohdasta ”Ilmoita ongelmasta” kopioidaan leikepöydälle ohjelman versio, järjestelmätiedot ja viimeisimmät ongelmat, jolloin tiedot, kuten polut, nimet ja avaimet, on poistettu. Näin virheilmoitukseen voidaan liittää kaikki tarvittavat tiedot ongelman syyn selvittämiseksi.

## Ohjelman riippuvuudet

### - Python-versio 3.11 tai uudempi

### - Täydellinen tai osittainen Tasker-XML-tiedosto: backup.xml tai muu Taskerin viety XML-tiedosto

&nbsp;&nbsp;&nbsp;Sinua pyydetään paikantamaan ja valitsemaan Taskerin viemä XML-tiedosto (esim. backup.xml) työpöydältäsi, Taskerin version 5 tai version 6 luomana. Voit myös valinnaisesti hakea sen suoraan Android-laitteestasi (katso [huomautus 2](#2)).

### - AI-analyysi

&nbsp;&nbsp;&nbsp;Tämä vaatii voimassa olevan API-avaimen, jos käytät palvelinpohjaista analyysiä, ja/tai Ollaman asentamisen paikallista analyysiä varten (katso [huomautus 3](#3)).

## Asennus

Tämä ohjelma ja kaikki sen esivaatimukset vievät noin 230 Mt tilaa. Suositellaan asentamista virtuaaliympäristöön (vaihtoehto 2).

| | pip| uv |
|---|---|---|
| Asenna| `python -m pip install maptasker -U` | `uv add maptasker` |
| Asenna käyttäen AI-analyysiä| `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| Suorita| `maptasker` | `uv run maptasker` |

AI-analyysitoiminnot vaativat lisäkirjastoja (OpenAI, Anthropic, Google ja Ollama). MapTasker ei asenna niitä automaattisesti; jos haluat käyttää niitä, asenna MapTasker `ai`-lisäosan kanssa, kuten toisella rivillä on esitetty.

### Asennetaan virtuaaliympäristöön

`xxx` on hakemisto, johon haluat asentaa virtuaalisen ympäristön.

2- Asentaaksesi sen virtuaaliseen ympäristöön, kirjoita seuraava komento terminaaliin/komentoriville:

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

  ...tai...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## Käyttö

### Pikaohje

1. Suorita `maptasker` (tai `uv run maptasker`). MapTasker-ikkunassa avautuu selainikkuna osoitteessa `http://127.0.0.1:8080` tai seuraava vapaa portti, jos portti 8080 on käytössä.
2. Lataa konfiguraatio kohdasta **Suoritus**, joka löytyy oikeanpuoleisesta paneelista:
   - **Valitse paikallinen XML-tiedosto**: Valitse tietokoneelta Taskerin varmuuskopio- tai vientitiedosto (XML).
   - **Lataa esimerkkikonfiguraatio**: tämä on luotu näytekopio, jonka avulla voit tutustua ohjelmaan, jos sinulla ei ole omaa konfiguraatiota käytettävissä.
   - **Hae XML-tiedot Android-laitteesta**: hae tiedot puhelimestasi (katso [Huomautus 2](#2)).
3. Valitse **Kartta**, **Kaavio** tai **Puunäkymä** kohdasta **Näyttötavat**. Vasemmalla olevat asetukset (tarkkuustaso, ehdot, nimet, fontti) määrittävät, mitä näytetään.
4. Kirjoita yläosassa oikeanpuoleiseen paneeliin hakukenttään **Etsi komento...** löytääksesi muita työkaluja, kuten Health Check, Compatibility Check tai Missing Resources.

### Raportit komentorivilta<a id="reports-from-the-command-line"></a>

Health Check, Compare, Changes Since, Export ja kansion tarkkailu (watch) toimivat ilman ikkunaa, jolloin yöllinen Tasker-varmuuskopio voidaan tarkistaa automaattisesti (`cron`:sta, Tehtävien ajoittajasta, `launchd`:sta tai CI-työstä):

```
maptasker -healthcheck -file backup.xml                 # problems in a backup
maptasker -compare older.xml newer.xml                  # what differs between two backups
maptasker -changes_since week -file backup.xml          # what changed: today, week, month, all, a date, or 3d
maptasker -trend -file backup.xml                       # is the configuration getting healthier or messier
maptasker -export map -format md -file backup.xml       # the Map (or diagram) as md, json or pdf
maptasker -text export -file backup.xml                 # every piece of text a person reads, as a table to translate or edit
maptasker -text apply -table edited.csv -file backup.xml  # put the edited table back
maptasker -watch ~/TaskerBackups                        # record each new backup in the history
```

- **`-file`** ottaa varmuuskopion tai käyttää kansiota (josta käytetään uusin **`.xml`** -tiedosto). **`-outdir`** määrittää, minne tiedostot tallennetaan, ja **`-save`** tallentaa myös raportin tiedostona, kuten ikkunassa tehdään.
- **Raportti lähetetään ainoastaan vakiotulostevirtaan**; kaikki muu lähetetään vakiovirhevirtaan, joten `maptasker -healthcheck -file backup.xml > report.txt` tuottaa selkeän raportin.

- **Historia.** Ladattu varmuuskopio tallennetaan kokoonpanohistoriaan, jota `-changes_since` käyttää.
  - `-watch FOLDER` tallenta jokaisen uuden, valmiin varmuuskopion, joka ilmestyy `FOLDER`:ään, ja tiedostopäivämäärä merkitään, joten historia täyttyy päivinä, jolloin et edes avaa MapTaskeria.
  - `-watch FOLDER -once` tarkistaa kerran, suoritettavan ajoitetun tehtävän osalta.
  - Historia tallennetaan `MapTasker_Timeline`-kansioon, joka sijaitsee MapTaskerin käynnistyskansiossa. Aikataulutetun tehtävän tulisi käyttää `-history_dir`-asetusta viittaamaan samaan kansioon kuin ikkunakin.

- **Muut asetukset eivät muutu.** Nämä suoritukset eivät koskaan avaa selainta eivätkä muuta ikkunan tallentamia asetuksia.

- **Palautuskoodit** mahdollistavat sen, että skripti reagoi tulokseen:

  | Koodi | Merkitys |
  |---|---|
  | 0 | Valmis, ja raportoitavaa ei ollut |
  | 10 | Raportti löysi jotain: Health Check -virheitä (`-fail_on warning` sisällyttääksesi varoitukset, `-fail_on never` jättääksesi ne huomiotta), tai eroja |
  | 11 | `-changes_since`-komennolla ei ollut aiempaa konfiguraatiota vertailtavaksi (ensimmäinen ajo käynnistää historian) |
  | 1 | Ohjelmavirhe |
  | 2 | Tiedostoa ei voitu kirjoittaa (mukaan lukien `-outdir`-kansio, jota ei voida käyttää), tai tulostetta ei voitu luoda |
  | 3 | Tiedosto ei ole kelvollinen Tasker-varmuuskopio |
  | 5 | Pyydettyä yksittäistä Projectia, Profilea tai Taskia (`-project`, `-profile` tai `-task`) ei löytynyt |
  | 6 | Tiedostoa ei annettu, tai tiedostoa/kansiota ei ole olemassa |
  | 7 | Virheellinen valinta, kuten väärä väri, tuntematon `-fail_on`-arvo, tai tiedoston vertaaminen itseensä |
  | 8 | Pyyntö Tasker-palvelinta ajavalle Android-laitteelle epäonnistui |

## Ohjelman tulosteet

MapTasker tuottaa useita tulostetiedostoja, sekä työpöydälle että Android-laitteelle.

Katso [wiki](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output) saadaksesi täydellisen luettelon MapTaskerin tuottamista tulosteista.

## Lisää: [[Runtime-asetukset]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[Esimerkkituloste]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## Projektin rakenne

Lyhyt yleiskatsaus päätiedostoista ja niiden tarkoituksesta:

- `maptasker/`: Sisältää sovelluksen perusohjelmakoodin.
  - `maptasker/src/`: Pääasialliset Python-lähtekooditiedostot MapTaskerin logiikalle, jaettuna alipaketteihin kerroksittain.
    (yksi kerros voi tuoda vain alempana olevat; `lint-imports` varmistaa tämän):
    - `gui/`: NiceGUI:n ikkunat, dialogit ja niiden tapahtumankäsittelijät.
    - `device/`: Mitä MapTasker tekee Android-laitteella, käyttäen Taskerin HTTP-palvelua.
    - `mapops/`: massinen korvaaminen, uudelleenjärjestely, korjaaminen, palauttaminen ja suunnittelu; sekä TaskerNet- ja valmiusvälineet.
    - `analysis/`: kysymyksiä, jotka on asetuksen yhteydessä ja joihin vastauksia ei voida muuttaa.
    - `mapgen/` ja `edit/`: varmuuskopion lataaminen ja kartan rakentaminen sen pohjalta, sekä tehtävän, profiilin, projektin ja kohtauksen editointityökalut.
    - `core/`: tilanne, Tasker-toimintojen taulukot ja jaetut työkalut.
    - `mapit.py`, `progargs.py`, `runcli.py`, `rungui.py`, `clireports.py`: pääsykohteet.
  - `maptasker/assets/`: Staattiset resurssit, kuten ikoon, kuvat ja JSON-tiedot, joita sovellus käyttää.
  - `maptasker/locale`: kielilähteet käännösten tekemiseen.
- `documentation_images/`: Kuvia, jo käytetään tässä README-tiedostossa ja muussa dokumentaatiossa.
- `tools/`: kehityksen aikana käytetyt työkalut.
- `tests/`: Sisältää testausohjelmia ja niihin liittyviä tiedostoja, joilla varmistetaan koodin laatu.
- `maptasker/main.py`: Komennon `maptasker` taustalla oleva lähtökohta. Kloonatusta arkistosta käynnistä `python -m maptasker.main`.
- `LICENSE`: Projektille tarkoitettu MIT-lisenssitiedosto.
- `README.md`: Tämä tiedosto.
- `Changelog.md`: Muutosten kirjaus jokaisessa versiossa.
- `pyproject.toml`: Projektin metadatan ja rakennusjärjestelmän asetukset.

## Lisenssi

Tämä projekti on lisensoitu [MIT-lisenssin](../LICENSE) alaisena.

MIT-lisenssi on sallittu vapaan ohjelmiston lisenssi, joka on peräisin Massachusetts Institute of Technologysta (MIT). Sallittuna lisenssinä se asettaa vain hyvin rajoitetut rajoitukset uudelleenkäytölle, ja sillä on siksi korkea lisenssiyhteensopivuus.

Lyhyesti sanottuna tämä tarkoittaa, että saat vapaasti:

- **Käyttää**: Käyttää ohjelmistoa mihin tahansa tarkoitukseen (kommerciaaliseen tai yksityiseen).
- **Muokata**: Muokata ohjelmistoa.
- **Jakaa**: Jakaa alkuperäistä tai muokattua ohjelmistoa.
- **Alilisensoida**: Alilisensoida ohjelmiston.

Sinun täytyy:

- **Sisällyttää tekijänoikeus**: Sisällyttää alkuperäinen tekijänoikeusilmoitus ja itse lisenssi mihin tahansa olennaiseen osaan ohjelmistosta.

Ohjelmisto toimitetaan "SELLAISENAAN", ilman minkäänlaista takuuta. Täyden lisenssitekstin löydät tiedostosta [LICENSE](../LICENSE).

## Vianmääritys ja usein kysytyt kysymykset

**K: `MapTasker_Map.txt`-kaavio näyttää väärin kohdistetulta Windowsin Muistiossa (Notepad).**

V: Muistio ei välttämättä käsittele tämän tiedoston välejä oikein.

Suositellaan käyttämään toista tekstieditoria, kuten Notepad++:aa, VS Codea tai Typepadia (ja asettamaan se oletukseksi `.txt`-tiedostoille). Varmista, että 'tekstin rivitys' on pois päältä ja että käytössä on tasalevyinen fontti.

**K: Miten hankin Tasker-XML-tiedoston suoraan Android-laitteestani?**

V: Edellytykset:

1- Selaimen ja Android-laitteen on oltava samassa paikallisverkossa.

2- Seuraavat kaksi esimerkki-Tasker-projektia on asennettava kohde-Android-laitteeseen, ja niissä kaikkien profiilien on oltava käytössä:

  ['HTTP-palvelinesimerkki' Tasker -projekti](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)
['Tasker HTTP API' Tasker -projekti](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

Lisätietoja on saatavilla tämän ohjeen [kohdassa 2](#2).

**K: Kaavion yhdysviivat ovat väärin kohdistettuja kiinan-, korean- tai japaninkielisten nimien kohdalla.**

V: Tämä on tunnettu ongelma, joka liittyy näiden kielten fonttimittoihin kaaviokirjastossa.

**K: Miksi joitakin Task-toimintoja (actions) ja Profile-tiloja/tapahtumia (states/events) ei voi muokata/lisätä?

V: Joissain tapauksissa näiden actions-, events- tai states-toimintojen vaatimat tiedot ovat saatavilla vain Androidilla ja/tai Taskerin sisällä. Näiden muokkaamisen sallimisesta seuraisi puutteellinen Task tai Profile, mikä aiheuttaisi Taskerin virhetoiminnan.

## Huomautukset

Yksityiskohdat joistakin kohdista, jotka mainittiin "Vianmääritys ja usein kysytyt kysymykset" -osiossa, on säilytetty tässä lisäkontekstia varten.

### 1
**Windows 11 -erityispiirteet:**

- Ainoastaan Windows 11 on tuettu. Mitkään aiemmat Windows-versiot eivät ole tuettuja.
- `MapTasker_Map.txt`:n näyttöongelmissa Muistiossa käytä vaihtoehtoista tekstieditoria, kuten Typepadia, ja aseta se oletukseksi `.txt`-tiedostoille.

### 2
**XML:n suora hakeminen Androidista:**

Hakeaksesi Tasker-XML-tiedoston suoraan:

- Varmista, että sekä tietokone että Android-laite ovat samassa paikallisessa verkossa ja että Tasker on käynnissä.
- Sekä ['Http Server Example' Tasker -projekti](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example) että ['Tasker HTTP API' Tasker -projekti](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API) on oltava asennettuna ja aktiivisena Android-laitteessa, ja palvelimen on oltava käynnissä. Muista suorittaa tehtävä "Päivitä GD HTTP -tiedot" ja (vain ensimmäisellä käyttökerralla) syöttää Google Drive -tunnuksesi, kun sitä pyydetään.
  - HUOM: MapTaskerissä on mahdollisuus asentaa valmis ”Http Server Example” -esimerkki. Tämä asennusvaihtoehto löytyy ”HAE XML-TIETOJA ANDROID-LAITTEESTA” -valikosta. Jotta tämä toimisi, sinulla täytyy kuitenkin olla ”Tasker HTTP API” asennettuna etukäteen.
- Kun tiedosto on haettu, XML-tiedosto tallennetaan työpöydälle, eikä sitä tarvitse ladata uudelleen, ellei sitä ole muutettu.
- Useita muita MapTasker-ominaisuuksia pyytävät ensin luvaksesi käyttää niitä Android-laitteellasi.

### 3
**AI-tuki**

AI-analyysi on käytettävissä vain graafisen käyttöliittymän kautta. Voit suorittaa analyysin käyttäen vain yhtä Projectia, Profilea, Taskia tai Scenea. Tuki on saatavilla palvelinpohjaisille OpenAi (ChatGPT)-, Gemini- ja Anthropic-malleille, sekä paikallisesti ajettaville Llama-malleille.

Llama-pohjaiset mallit on tuettuja [Ollaman](https://ollama.com/) kautta, joka sinun täytyy manuaalisesti ladata, asentaa ja ajaa kerran palvelimen asettamiseksi työpöydällesi. MapTasker lataa Llama-mallit puolestasi dynaamisesti, jos niitä ei ole vielä ladattu.

MapTasker ei sisällä AI-kirjastoja (OpenAI, Anthropic, Google ja Ollama), eikä se asenna niitä automaattisesti. Jos haluat käyttää AI-analyysejä, asenna MapTasker `ai`-lisäosan (tai `pip install "maptasker[ai]"`- tai `uv add "maptasker[ai]"`-lisäosan) kanssa. Jos suoritat analyysin ilman tarvittavaa kirjastoa, MapTasker näyttää varoituksen, jossa kerrotaan puuttuvan paketin nimi ja asennuskomento. Näin ollen, jos et aio käyttää AI-toimintoja, sinun ei tarvitse asentaa ylimääräisiä kirjastoja.

## Sovelluksen muokkaukseen ja analyysiin liittyvät varoitukset
**MapTaskerin muokkaukseen ja analyysiin liittyvät varoitukset**

Lisätietoja on dokumentissa [Caveats](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md).

## Tehtävälista (ei erityisessä järjestyksessä)

- [x] Tehtävätestit – Tallenna ja vertaile tehtävien vaiheiden sessioita ennen ja jälkeen muutosten tekemisen

- [x] Lämpökartta, joka näyttää reaaliaikaiset tulipalot tietyn ajanjakson aikana, paljastaa, milloin tulipalot tapahtuvat.

- [x] Tulossa olevan varaston, joka on samanlainen kuin lähtevän varaston, mutta koskee tullessa olevia tuotteita.

- [x] Muistiinpanot ja tunnisteiden tuki

- [ ] Omat mallikirjastot: Tallenna uudelleenkäytettäviä toimintojaksoja, tehtäviä ja profiilimalleja ja lisää ne parametrien avulla.

- [ ] Kolmen tietojen yhdistäminen, jotta kaksi erillistä varmuuskopioa voidaan yhdistää

## Tietosuojaseloste

Mitään tietoja ei kerätä ja lähetetä verkon yli minulle tai millekään kolmannelle osapuolelle, lukuun ottamatta alla lueteltuja (verkkoliikenne).

AI-avainesi säilytetään käyttöjärjestelmäsi avainhallinnassa (macOS:ssä Keychain, Windowsissa Credential Manager, Linuxissa Secret Service). Vain sellainen tietokone, jossa ei ole avainhallintaa, saa avaimet tiedostona, joka tallennetaan omaan konfiguraatiokansioosi ja jonka voit lukea itse.

Kun ilmoitat virheestä, sinua pyydetään todennäköisesti toimittamaan virheen tulosteloki ja XML-tiedostosi, joita molempia käytetään vain ohjelman virheenkorjaukseen ja jotka poistetaan sen jälkeen välittömästi.

Verkkoliikenne on seuraavaa:

- Paikallinen LAN-liikenne, kun XML-tiedot haetaan suoraan Android-laitteestasi.
- Kun ohjelma käynnistetään kerran päivässä, tarkistetaan sivustolta pypi.org, onko uusi versio saatavilla.
- Päivitä ohjelma osoitteesta pypi.org (`pip`:n kautta), jos käyttöliittymässä on valittu ”Päivitä”.
- Lue tiedosto ’Changelog.md’ kansiosta ’<https://github.com/mctinker/Map-Tasker>’, jos ”Uudet ominaisuudet” on valittu käyttöliittymässä.
- Kun tarkistat TaskerNetistä päivityksiä, kysy 'taskernet.com'-palvelimelta tietoja jaetusta projektista, profiilista tai tehtävästä. Pyynnössä välitetään jaetun kohteen osoite sekä MapTaskerin nimi ja versio, mutta mitään tietoja käyttäjän omasta konfiguraatiosta ei lähetetä.
- Kun AI-analyysi tallennetaan, hae aikavyöhykkeesi osoitteesta 'ipinfo.io', jotta tiedostoon voidaan lisätä päivämäärä. ipinfo.io näkee julkisen IP-osoitteesi, aivan kuten mikä tahansa muu verkkosivusto, jolla vierailet.
- ’Ilmoita ongelmasta’ avaa GitHubin ongelmasivun selaimessa. ’Kopioi vianmääritystiedot’ tallentaa raportin leikepöydälle, josta polut, nimet ja avaimet on poistettu; mitään tietoja ei lähetetä, vaan voit lukea ja liittää raportin itse.
- LAN-yhteyden (MCP) kautta tehtävä ohjaus koskee vain puhelintasi paikallisessa verkossa.
- Käytä osoitetta api.openai.com, kun käytät AI-analyysiä minkä tahansa OpenAi-mallin kanssa. MapTaskerin tuloste lähetetään palvelimelle analysoitavaksi tavallisen API-pyynnön kautta. Sama koskee myös Claude- (Anthropic) ja Gemini- (Google) -malleja.
- Uudet ja päivitetty AI-mallit ladataan paikallisesti kansiosta '<https://ollama.com/library>', kun AI-analyysitoimintoa käytetään.
- Kun kuvaa tai videota sisältävää linkkiä klikataan, siihen pääsee käsiksi. Linkit ovat määritelty Tasker-toimintojen kuvauksissa ja TaskerNet-kuvauksissa käytetyn ‘<img src=https://...>’-HTML-tagin avulla. Esimerkkejä: imgur.com, Youtube, Dropbox, Google Drive jne.

## Osallistuminen

Osallistumiset ovat tervetulleita! Tässä muutamia tapoja osallistua MapTaskerin kehitykseen:

**Virheiden ilmoittaminen:**

- Jos löydät virheen, avaa issue [GitHubin Issues-sivulla](https://github.com/mctinker/Map-Tasker/issues).
- Sisällytä mahdollisimman paljon yksityiskohtia:
  - Vaiheet virheen toistamiseksi.
  - Odotettu käytös ja todellinen käytös.
  - Käyttöjärjestelmäsi ja Python-versiosi.
  - MapTasker-versio.
  - Tasker-XML-tiedostosi olennaiset osat (jos sovellettavissa, ja varmista, että mukana ei ole arkaluonteisia tietoja).
  - `maptasker.log`-tiedosto, jos se on luotu `-debug`-valinnalla.

**Parannusehdotukset:**

- Avaa issue GitHubissa ja kuvaile ehdotuksesi.
- Selitä käyttötapaus ja miksi tämä parannus olisi hyödyllinen.

**Pull Requestit:**

- Jos haluat osallistua koodilla:
    1. Forkkaa repositorio.
    2. Luo uusi branch ominaisuudellesi tai virheenkorjaukselle (esim. `feature/new-output-format` tai `fix/xml-parsing-error`).
    3. Tee muutoksesi.
    4. Varmista, että koodisi noudattaa Black-koodityyliä (kuten badge osoittaa).
    5. Lisää testejä muutoksillesi `tests/`-hakemistoon, jos sovellettavissa.
    6. Varmista, että kaikki testit menevät läpi.
    7. Lähetä pull request `Master`-branchiin.

**Koodityyli:**

- Tämä projekti käyttää [Ruffia](https://docs.astral.sh/ruff/formatter/) koodin muotoiluun. Varmista, että osallistumisesi on muotoiltu Ruffilla.

Arvostamme apuasi MapTaskerin kehittämisessä!

## Tunnetut ongelmat

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021, Clippy](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/), [OpenAi](https://openai.com/), [Claude AI](https://claude.ai), [Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
