"""Filipino text of the page tours (tours.py), step for step.

Each list holds (title, body) for the same steps, in the same order, as its English
tour in tours.py; a list of another length is ignored and the English text shown.
Button labels, page names and acronyms stay in English, as they appear on screen.
When a tour changes in tours.py, change its Filipino text here too
(tests/test_tours.py checks the step counts match).
"""

TOURS = {
    "home_page": [
        ("Maghanap at magtanong sa iisang box",
         "Subukan ang “due ngayong linggo”, pangalan ng kasamahan o numero ng claim. Pumili ng kategorya sa All results at pindutin ang Full results para makakita pa ng mga tugma. Kung walang tugma, subukan ang isang iminungkahing salita. Para sa “sino ang nasa opisina ngayon?”, piliin ang Ask. Gamitin ang Ctrl-K o ang magnifier para maghanap kahit saan."),
        ("Team, Me o Calendar",
         "Ipinapakita ng Team ang unit mo ngayong araw. Ang Me ay para lang sa sarili mong breaks, filings at requests. Binubuksan ng Calendar ang buong office calendar nang hindi umaalis sa page na ito."),
        ("Sino ang nasaan ngayon",
         "Ilan sa team mo ang nasa office, naka-work from home, nasa field o naka-leave. Pindutin ang isang grupo para makita ang mga pangalan, o ang Day by day para sa buong linggo."),
        ("Ang status mo",
         "Ang wellness hours mo ngayong linggo, ang work arrangement mo, at kung nasaan ka. Pindutin ang isang tile para buksan ito."),
        ("Needs you",
         "Mga naghihintay sa iyo: break na kailangang i-check in, arrangement na i-file, request na i-approve. Pindutin ang isang linya para gawin ito. Kapag wala nang laman ang listahan, updated ka na."),
        ("Ang linggo mo",
         "Ang susunod na pitong araw mula sa office calendar: meetings, biyahe, holidays at kung sino ang wala. Sa Me, pindutin ang isang araw para makita ang laman nito. Buksan ang calendar para magdagdag."),
        ("Wellness at work arrangement",
         "Buksan ito para sa mga chart ng team mo: wellness hours na nagamit, work arrangements na na-file at activities na naisagawa. Bawat chart ay may link sa buong page nito."),
        ("Shortcuts",
         "Isang pindot lang para mag-request ng wellness break, i-file ang work arrangement mo, mag-reserve ng room, mag-file ng travel o humingi ng supplies."),
    ],
    "calendar": [
        ("Pumili ng layout",
         "Ipinapakita ng List ang mga paparating. Ang People ay kung sino ang nasaan bawat araw. Ang Timeline, Week at Month ay parehong items na nakaayos ayon sa petsa. Tatandaan ng page ang pinili mo."),
        ("Magdagdag ng item",
         "Magdagdag ng meeting, training, biyahe, deadline o leave. Ilagay ang mga taong kasama para lumabas din ito sa calendar nila."),
        ("Maghanap at piliin kung kanino",
         "Hanapin ang titles, lugar at tao. Gamitin ang Whose para lumipat sa sarili mong items, sa section mo, sa division mo o sa lahat ng nakikita mo."),
        ("I-filter ang calendar",
         "Ipakita lang ang isang type, status, tag o unit. Bawat filter na gamit mo ay lalabas bilang chip; pindutin ang ✕ nito para alisin."),
        ("More",
         "Quick add, mag-reserve ng conference room, tingnan ang birthdays, at i-set up ang calendar mo sa phone."),
    ],
    "work_arrangement": [
        ("Ang schedule mo ngayon",
         "Ipinapakita nito ang arrangement na umiiral ngayong half-month: regular on-site, compressed workweek, o work-from-home day. Kung walang na-file, regular schedule ka."),
        ("Mag-file para sa susunod na period",
         "Bawat bukas na period ay may deadline. Mag-file para dito, o humingi ng pagbabago kung may approved na. Nagsasara ang filing sa Biyernes bago magsimula ang period."),
        ("Walang arrangement?",
         "Naka-leave o naghihintay ng desisyon mula sa labas ng bureau? Markahan ang sarili mo dito na may maikling dahilan para hindi blangko ang row mo. Hindi na ito kailangang i-approve."),
        ("Naka-mark kang walang arrangement",
         "Lumalabas ang dahilan mo sa ANNEX C at dala ito sa bawat bagong period. I-update ang dahilan dito, o alisin ang tag kapag may arrangement ka nang ifa-file."),
        ("Para sa chiefs at sa Admin Officer",
         "Buksan ang approvals queue para desisyunan ang requests ng staff mo, o ang period schedule para makita ang buong team at i-download ang ANNEX C."),
    ],
    "work_arrangement_file": [
        ("I-file ang work arrangement mo",
         "Isang arrangement bawat half-month period. Mapupunta ito sa approver mo, at mananatili ang kasalukuyang arrangement mo hanggang magdesisyon sila."),
        ("Piliin ang period",
         "Piliin kung aling half-month ang ifa-file mo. Bawat pagpipilian ay may filing deadline."),
        ("Piliin ang arrangement mo",
         "Regular on-site, compressed workweek o work-from-home day. Sa huling dalawa, piliin ang araw; may babala kung kakaunti na lang ang kasamahang maiiwan on-site sa araw na iyon."),
        ("Ipadala para ma-approve",
         "Magdagdag ng note sa itaas kung gusto mo, saka ipadala. Tingnan ang resulta sa My work arrangement; puwede mo itong i-withdraw habang naghihintay pa."),
        ("Walang bukas?",
         "Kung walang bukas na period, sarado muna ang filing. Bumalik pagkatapos ng susunod na cut-off, o hilingin sa admin na buksan ulit ang isang period."),
    ],
    "work_arrangement_day": [
        ("Day o Week",
         "Isang araw ang makikita sa Day. Sa Week, makikita ang buong linggo ng napiling petsa."),
        ("Pumili ng araw",
         "Gamitin ang mga arrow para laktawan ang weekend, o pumili ng petsa at pindutin ang Go. Pindutin ang Back to today para bumalik sa araw na ito."),
        ("Ang araw sa isang tingin",
         "Pumili ng bilang para salain ang listahan. Maghanap gamit ang pangalan, posisyon o section. Pindutin ang Clear filters para makita muli ang lahat."),
        ("Sino ang nasaan",
         "Makikita sa bawat grupo kung saan magtatrabaho o kung sino ang walang pasok. Ang Pending approval ay naghihintay pa ng desisyon."),
        ("Ano ang ipinapakita nito",
         "Buksan ang gabay para makita kung paano ginagamit ang ulat sa linggo, mga biyahe sa calendar at Annex C. Hindi sinusubaybayan ng Office Connect ang aktuwal na pagpasok."),
    ],
    "work_arrangement_schedule": [
        ("Fina-file na ang susunod na period",
         "Ang approvals ngayong linggo ay para sa susunod na period. Buksan ito o i-download ang ANNEX C nito dito para tamang sheet ang ma-print mo."),
        ("Isang period sa isang tingin",
         "Gamitin ang earlier at later para lumipat ng period. Ipinapakita ng tiles kung ilan ang nag-file, ilan ang approved o naghihintay, at ang araw na pinakakaunti ang tao on-site."),
        ("I-download ang ANNEX C",
         "Kunin ang ANNEX C ng period bilang Excel o PDF, o ang dalawang half ng buwan sa iisang Excel file. Approved arrangements lang ang napi-print."),
        ("Sino ang on-site bawat araw",
         "Tingnan bawat weekday kung kulang ang tao. Nakalista sa ilalim ng table ang mga hindi pa nag-file para mapaalalahanan mo sila bago ang deadline."),
        ("Ang buong roster",
         "Lahat ng nasa view mo kasama ang arrangement at status nila. Puwede ring markahan ng admins ang hindi nagla-log in, halimbawa ang naka-leave."),
    ],
    "wellness": [
        ("Ang companion mo",
         "Lumalaki ang companion mo habang nag-iipon ka ng points. Pindutin ito para alagaan. Palitan ang pangalan o itsura nito sa profile mo."),
        ("Points at streak",
         "May points ang mga break na nakuha at reflections, at bawat sunod-sunod na linggo ay dagdag sa streak mo. Simula Enero 2027, may points na rin ang on-time na pag-file ng work arrangement at iba pang tasks."),
        ("Ang 2 oras ngayong linggo",
         "Puwede kang kumuha ng hanggang 2 oras na wellness break bawat linggo. Ipinapakita ng dots ang oras na nagamit na. Pindutin ang Request a break para mag-book ng oras."),
        ("Ang break requests ko",
         "Subaybayan ang bawat request. Pagkatapos ng approved na break, pindutin ang Check in para i-record ito at makakuha ng points. I-withdraw ang request kung magbago ang plano mo."),
        ("Para sa section chiefs",
         "Buksan ang approvals mo, tingnan kung paano ginagamit ng section mo ang oras nito, o i-file ang break na kinuha ng staff mo pero hindi na-file sa oras."),
    ],
    "wellness_apply": [
        ("Natitirang oras",
         "Ilan pa sa 2 oras ngayong linggo ang puwede mong i-request. Kasama na sa bilang ang request na naghihintay ng approval."),
        ("Pumili ng araw",
         "Pumili ng workday ngayong linggo."),
        ("Isa o dalawang oras",
         "Kunin ang 2 oras nang tuloy-tuloy o hatiin sa dalawang 1-oras na break."),
        ("Oras ng simula",
         "Mga oras lang na puwede pang i-book ang ipinapakita. Pumili ng slot, o i-type ang eksaktong oras."),
        ("Ano ang balak mong gawin",
         "Pumili ng healthy activity, gaya ng exercise o pahinga. Piliin ang Others at ilarawan kung wala ito sa listahan."),
        ("Ipadala para ma-approve",
         "Mapupunta ang request mo sa approver mo, na nakapangalan sa button. Aabisuhan ka kapag nagdesisyon na sila."),
    ],
    "wellness_leaderboard": [
        ("Piliin ang period",
         "Tingnan ang buwang ito, quarter na ito o all time. Sa buwan o quarter, points lang na nakuha sa loob nito ang binibilang."),
        ("Piliin kung kanino ihahambing",
         "Ihambing ang companion mo sa section mo, division mo o sa buong bureau. Buong bureau ang simula."),
        ("Ang puwesto mo",
         "Ang rank at points mo para sa period at grupong pinili mo."),
        ("Lahat ng companion",
         "Pangalan lang ng companion ang lumalabas para sa bawat tao. Naka-highlight ang row mo. Ipinapakita ang points, breaks, streaks at badges ng bawat isa."),
        ("Paano umangat",
         "Kunin ang lingguhang wellness break mo at alagaan ang companion mo. Kapag tabla, mauuna ang may mas mahabang care streak, saka ang may mas maraming badges."),
    ],
    "wellness_approvals": [
        ("Ang approvals mo",
         "Lahat ng naghihintay ng desisyon mo, nasa iisang lugar. Sinasabi ng heading kung ilang requests ang naghihintay."),
        ("Pumunta sa isang queue",
         "Wellness breaks, work arrangements at conference room requests, kasama kung ilan ang naghihintay sa bawat isa. Nauuna ang mga queue na may requests."),
        ("Wellness breaks",
         "Mga break request ng staff mo. Tingnan ang araw, oras at activity, saka i-approve o i-deny."),
        ("Work arrangements",
         "Pumili ng period o tingnan ang Changes at Flagged. Ihambing ang hinihiling na iskedyul sa kasalukuyan at tingnan ang babala kung kakaunti ang maiiwan sa opisina."),
        ("Conference room",
         "Mga room request. Ipinapakita ang mga magkasabay na request sa parehong oras para ma-decline mo ang mga ito."),
        ("Suriin ang desisyon mo",
         "Piliin ang Approve o Deny para makita ang epekto sa iskedyul. Puwede kang magdagdag ng mensahe para sa empleyado bago kumpirmahin."),
    ],
    "wellness_team": [
        ("Piliin ang linggo",
         "Gamitin ang arrows para makita ang ibang linggo. Nandito rin ang File a late break."),
        ("I-download ang register",
         "Piliin ang mga petsa at i-download ang Annex A register sa Excel. Burahin ang dalawang petsa para makuha ang buong register."),
        ("Ang linggo sa isang tingin",
         "Gaano karami sa lingguhang entitlement ang nagamit, ilang requests ang naghihintay, at ilang breaks ang may reflection."),
        ("Ayon sa section at tao",
         "Tingnan ang oras na nagamit kumpara sa oras na entitled bawat section, saka ang pending, approved at completed na breaks ng bawat tao."),
        ("Mga request na naghihintay pa",
         "Lahat ng request na hindi pa nadedesisyunan, mula sa kahit anong linggo. May marka ang mga naghihintay nang dalawang araw o higit pa."),
    ],
    "wellness_late": [
        ("Piliin ang staff",
         "Piliin ang taong kumuha ng wellness break pero hindi ito na-file sa oras."),
        ("Kailan ito",
         "Ilagay ang petsa at oras ng simula. Dapat weekday ito, hanggang sa unang araw ng nakaraang buwan."),
        ("Gaano katagal",
         "Piliin kung ilang oras ang break."),
        ("Activity at dahilan",
         "Piliin ang activity, saka sabihin kung bakit late itong na-file. Makikita ng approver at ng staff ang dahilan."),
        ("I-file ito",
         "Kapag ang section chief ang nag-file, approved agad ang break. Kapag administrator ang nag-file, mapupunta ito sa chief para magdesisyon."),
    ],
    "rooms": [
        ("Mga tab ng conference room",
         "Tingnan ang availability, subaybayan ang reservations mo, at i-check ang meal requests mo. May dagdag na tabs ang Administrative Section para sa approvals, closures at door display."),
        ("Lumipat ng linggo",
         "Gamitin ang arrows para makita ang ibang linggo, o Today para bumalik sa linggong ito."),
        ("Basahin ang board",
         "Ipinapakita nito ang pinakamaagang petsang puwede kang mag-request at ang ibig sabihin ng bawat marka: free, requested, booked, yours o unavailable."),
        ("Piliin ang oras mo",
         "Pindutin ang isang free na oras, saka isa pa sa parehong araw, para pumili ng range. Pagkatapos, punan ang meeting details sa request form at ipadala."),
        ("Buksan ang request form",
         "Sa phone o maliit na screen, pindutin ang + Request para ikaw mismo ang maglagay ng petsa, oras at meeting details."),
        ("Ang reservations mo",
         "Ipinapakita ng bawat request ang status nito at ang susunod na hakbang. Ang Approved ay sa iyo na ang room; ang Requested ay naghihintay pa sa Administrative Section."),
        ("I-withdraw ang reservation",
         "Hindi mo na kailangan ang room? Pindutin ang Withdraw, magdagdag ng dahilan kung gusto mo, at i-confirm. Magiging free ang oras para sa iba."),
    ],
    "rooms_meals_mine": [
        ("Meal requests",
         "Mag-request ng meals para sa kahit anong activity o venue, kahit walang room booking. Ipinapakita ng My meal requests ang lagay ng bawat isa."),
        ("Ilarawan ang activity",
         "Ilagay ang title, petsa, venue at bilang ng tao. Ipadala ito nang hindi bababa sa 2 calendar days bago ang activity."),
        ("Piliin ang meals",
         "I-tick ang bawat meal na kailangan mo at itakda ang delivery time nito. Ilagay ang dietary needs sa box sa itaas."),
        ("Submit",
         "Walang approval step. Ang Administrative Section ang mag-oorder ng meals; subaybayan ang progress sa My meal requests."),
    ],
    "meals_mine": [
        ("Ang meal requests mo",
         "Mag-request ng bagong meals dito, o bumalik sa tab na ito para makita ang lagay ng bawat request."),
        ("Paano malalaman kung pumasok na",
         "Buksan ito para malaman ang ibig sabihin ng bawat status. Ang Ordered ang confirmation mo. Hindi ka aabisuhan sa mga pagbabago, kaya i-check ang page na ito."),
        ("Bawat request at ang meals nito",
         "Buksan ang isang reference para makita ang details. Ipinapakita ang status ng bawat meal kasama ang petsa kung kailan ito huling na-mark."),
    ],
    "travel_mine": [
        ("Mga tab ng travel claim",
         "Dito mo makikita ang mga claim mo, mabubuksan ang claims table, makakapag-file ng bagong claim, o masisilip ang policy rates na gamit sa mga form."),
        ("May kailangang i-liquidate",
         "May cash advance na naibigay na pero wala pang liquidation. Gamitin ang link para i-file ito."),
        ("Mga activity na baka kailangan ng claim",
         "Lumalabas dito ang mga in-person at hybrid na activity na kasali ka. Piliin ang File a claim para magsimula, o No claim needed para itago ito."),
        ("Wala sa calendar?",
         "Gamitin ito para mag-file ng travel na wala sa listahan sa itaas."),
        ("Mga na-file mo",
         "Lahat ng claim na sinimulan mo, kasama ang status at due date. Buksan ang isa para makita ang checklist, mga form at susunod na hakbang."),
        ("Sino ang susunod na kikilos",
         "Sa isang claim, sinasabi ng box na ito kung sino ang kailangang kumilos at ano ang susunod na gagawin."),
    ],
    "travel_review": [
        ("I-review ang travel papers",
         "Hinihiling ng mga traveller na pumili sa iyo na i-check mo ang mga form at attachment nila bago nila ipasa ang paper copies. Ang pag-approve dito ay hindi pag-approve o pagbayad sa claim."),
        ("Naghihintay sa iyo",
         "Nakalista dito ang bawat claim na ipinadala sa iyo. Piliin ang Review the papers para buksan ito."),
        ("I-check ang bawat dokumento",
         "Buksan ang bawat form at in-upload na file at tiyaking kumpleto at tama ito."),
        ("Itala kung ano ang mali",
         "Maglagay ng note sa bawat kulang o maling item, para alam ng traveller kung ano mismo ang aayusin."),
        ("Ibalik o i-approve",
         "Ipadala ang mga note mo para ibalik ang claim sa traveller, o i-approve kapag maayos na ang lahat. Alinman dito, makakatanggap ng email ang traveller."),
    ],
    "travel_verify": [
        ("Para saan ang page na ito",
         "May mga travel claim na kailangang kumpirmahin ng Administrative Section ang pamasahe, ruta o role. Dito mo itatala ang desisyon; walang anuman sa page na ito ang nagbabayad o nag-a-approve ng claim."),
        ("Mga flag na naghihintay sa iyo",
         "Bawat flag na naghihintay ng desisyon, kasama ang traveller at activity. Buksan ang reference para makita ang buong filing."),
        ("Itala ang desisyon mo",
         "I-tap ang Verified, o maglagay ng note at i-tap ang Reject. Hindi nito ina-approve o binabayaran ang claim; tatapusin pa ng traveller ang checklist."),
        ("Kamakailang napagpasyahan",
         "Ang mga pinakabagong desisyon ng section mo, kasama ang note at kung sino ang nagpasya."),
    ],
    "travel_receive": [
        ("Mga claim na tatanggapin",
         "Mga claim na minarkahan ng traveller na submitted. Nandito lang sila hangga't hindi pa dumarating sa Admin Unit ang signed papers."),
        ("Markahang natanggap",
         "I-tap ang Mark received pagdating ng papers, para makita ito ng traveller."),
        ("Kamakailang natanggap",
         "Mga claim na natanggap na. I-tap ang Undo kung may namarkahan nang hindi sinasadya."),
    ],
    "travel_preaudit": [
        ("Mga claim na handa nang pirmahan",
         "Ilan ang claim na minarkahang ready, at ilan pa ang may kailangang i-check bago ipadala ang papers sa FMS."),
        ("Ano ang ibig sabihin ng resulta",
         "Ang Nothing outstanding ay nangangahulugang walang nakikitang kulang ang platform. Hindi nito tinitingnan ang mismong papers. Pagpasyahan ang mga flag sa Verify travel flags."),
        ("Bawat claim, isa-isang tingnan",
         "Bawat punto ng memo ay lumalabas bilang Nothing outstanding, Check o Not applicable, kasama ang nakikita ng platform."),
    ],
    "documents": [
        ("Documents",
         "Subaybayan ang mga sulat, memo at request mula pagdating hanggang masagot o maipadala. Dito nagsisimula ang bawat screen sa section na ito."),
        ("Ang apat na pangunahing screen",
         "Nasa For me ang mga kailangan mong gawin. Nasa Inbox ang bagong mail na ire-register, kung humahawak ka ng records. Sa Records, mahahanap mo ang lahat ng dokumento, at ipinapakita ng Overview ang workload."),
        ("Mga shortcut mo sa phone",
         "Sa phone, nasa ibaba ang mga pangunahing screen: For me, Inbox kung humahawak ka ng records, Search, at New. I-tap ang More para sa Records at Overview."),
        ("Mag-register ng dokumento",
         "I-tap ang New document para itala ang papasok o palabas na dokumento. Puwede mong i-attach ang file at sabihin kung sino ang dapat kumilos dito."),
        ("Piliin ang gustong makita",
         "Ipinapakita ng My next steps ang mga dokumentong naghihintay sa iyo. Ipinapakita ng Mentions kung saan ka na-tag. Nakalista sa Shared work ang mga work task mo. May sariling listahan din dito ang mga director at division head."),
        ("Paliitin ang listahan",
         "Ipakita lang ang mga hakbang na ready para sa iyo, naghihintay sa iba o kailangang tingnan. Piliin ang Overdue only para makita ang mga atrasado. Sa My next steps, puwede ring piliin ang ngayong araw, bukas o ngayong linggo. I-tap ang Apply filters."),
        ("Ang shared work mo",
         "Nakalista sa Needs my action ang mga work task at desisyong naghihintay sa iyo. Nakalista sa Waiting for review ang mga naipasa mo. Buksan ang card para makita ang susunod na hakbang."),
    ],
    "work": [
        ("Shared work",
         "Nasa iisang lugar sa Shared work ang layunin ng task, ang lead nito at ang mga sulat nito. Gamitin ang mga link na ito para makita ang sarili mong mga task, lahat ng work item, progress ng team mo at ang pinakabagong usapan."),
        ("Ano ang kailangan sa iyo",
         "Nakalista sa Needs my action ang mga task at desisyong naghihintay sa iyo. Nakalista sa Waiting for review ang mga naipasa mo na at naghihintay sa ibang tao."),
        ("Isang task bawat card",
         "Ipinapakita ng bawat card ang task, ang susunod na hakbang at ang target date. I-tap ang button sa card para gawin ang susunod na hakbang. Internal lang ang target dates; nananatili pa rin ang official deadlines."),
        ("Magsimula ng work item",
         "Magsimula ng bagong work item kapag kailangan ng ilang tao sa isang task. Ilagay ang inaasahang resulta, ang lead at ang target date."),
    ],
    "supplies": [
        ("Paano gamitin ang Supplies",
         "Binubuksan ng mga link na ito ang bawat bahagi ng Supplies. Nakikita ng staff ang Home, Request supplies at My requests. Nakikita rin ng mga approver, custodian at administrator ang mga screen para sa trabaho nila."),
        ("Mag-request ng supplies",
         "I-tap ang Request supplies, piliin ang mga item at ilan ang kailangan mo, ilagay ang purpose, saka ipadala. Mapupunta ang request mo sa approver mo."),
        ("Naghihintay sa iyo",
         "Lumalabas dito ang mga request na naghihintay sa iyo, gaya ng draft na tatapusin o request na ibinalik para itama. I-tap ang button sa card para ituloy."),
        ("Subaybayan ang mga request mo",
         "Ipinapakita ng mga pinakabagong request mo kung nasaan na ang bawat isa, mula approval hanggang release. Kapag natanggap mo na ang mga item, kumpirmahin ito sa release."),
        ("Trabahong naghihintay sa iyo",
         "Binibilang ng bawat box ang mga record na puwede mong aksyunan, gaya ng approvals, items na ready nang i-issue o stock warnings. I-tap ang box para buksan ang listahan."),
    ],
    "advisories": [
        ("Advisories",
         "Gumawa, mag-approve at magpadala ng office advisories. Mababasa ng lahat ng naka-sign in na staff ang mga advisory na nakalista dito."),
        ("Magsimula ng advisory",
         "I-tap ang New advisory at sabihin kung para saan ito: isang activity, bagong activity o general notice. Nakalista sa Issued advisories for you ang mga ipinadala sa iyo."),
        ("Ang apat na hakbang",
         "Buksan ito para sa maikling bersyon: isulat ito sa Google Slides, i-a-approve ito ng Division Chief at saka ng Director, at ie-email ito sa mga taong pinili mo."),
        ("Maghanap ng advisory",
         "I-filter ayon sa division, status, buwan o audience, saka i-tap ang Filter."),
        ("Tingnan ang lagay ng bawat isa",
         "Ipinapakita ng mga bilang na ito kung ilang advisory ang draft, naghihintay ng approval, issued o kailangang tingnan. I-tap ang isa para ilista ang mga ito."),
    ],
    "office": [
        ("Ang office floor",
         "Ang companion ng bawat isa, nakapuwesto ayon sa status ngayong araw: Office, Café para sa work from home, Field, o On leave. I-tap ang kasamahan para mag-poke, kumaway o mag-high-five. I-tap ang sa iyo para ipalakad ito."),
        ("Map at mga view",
         "Lumilipat sa mga lugar ang Neighborhood map. Mas malapitang tingin ang bigay ng Full screen at Zoom. Ipinapakita ng People list ang lahat bilang simpleng tiles, mas madali sa maliit na screen."),
        ("Conference room",
         "Ipinapakita kung ginagamit ang room ngayon. I-tap ito para makita ang bookings o i-reserve ang room."),
        ("Magsabi ng kahit ano",
         "Mag-type ng maikling message o mag-tap ng quick reaction. Lalabas ito bilang bubble nang ilang segundo sa mga taong bukas ang page na ito, at hindi ito sine-save."),
    ],
    "logbook": [
        ("Sino ang mag-i-scan",
         "Ang mga taong pinili dito ang mag-i-scan ng office logbook bawat buwan. Makakatanggap sila ng reminder mula ika-25 hanggang may magmarka na scanned na ang buwan."),
        ("Paano mag-scan",
         "Buksan ang folder ng buwan sa Google Drive app, i-scan ang mga pahina bilang isang PDF, saka bumalik dito at pindutin ang Mark scanned."),
        ("Isang folder bawat buwan",
         "Ipinapakita ng bawat buwan kung na-scan na ito at may link sa Drive folder nito. Mabubuksan ng sinumang may office email ang mga folder."),
    ],
    "home": [
        ("Hanapin agad ang kahit ano",
         "Mag-type dito ng activity, resource person, report o page — o pindutin ang Ctrl-K (o i-tap ang magnifier sa itaas) kahit saan — para direktang pumunta roon. CSS side lang ang hinahanap ng box na ito; lahat ang hinahanap ng home page."),
        ("Pumili ng time window",
         "Itinatakda ng mga button na ito ang period para sa apat na summary figure sa ibaba — lumipat sa pagitan ng all-time at ng mga pinakabagong window."),
        ("Ang mga pangunahing numero mo",
         "Mga natanggap na response, mga taong na-rate, overall satisfaction at ilang activity ang nakakolekta ng feedback — lahat para sa window na pinili mo sa itaas."),
        ("Pumunta sa mga tool mo",
         "Binubuksan ng bawat card ang isang bahagi ng system — dashboards, reports, paper entry at admin tools — at ipinapakita lang ang puwede sa role mo."),
        ("Kailangan ng refresher?",
         "Buksan ang “?” na ito kahit kailan para ulitin ang tour ng isang page, o buksan ang buong written guide na nag-iipon ng lahat ng tour sa iisang lugar."),
    ],
    "create": [
        ("Bagong survey",
         "Itakda dito nang isang beses ang context ng activity, saka gumawa ng mga QR code na isi-scan ng mga tao para i-rate ito."),
        ("Paisa-isang hakbang",
         "Sundan pababa ang mga numbered section — event type, ang activity details, saka ang QR options."),
        ("Generate & save",
         "Kapag napunan na ang mga section, gagawin nito ang activity at ang mga QR code nito nang sabay-sabay."),
    ],
    "arta": [
        ("Iisang link para sa walk-in clients",
         "Nananatiling bukas para sa buong bureau ang QR code at link na ito. I-post ito sa desk o i-share online; walang kailangang gawin para sa bawat client."),
        ("Ang QR code",
         "Isi-scan ng mga client ang code na ito o bubuksan ang link sa ilalim nito para magbigay ng feedback."),
        ("I-download ito",
         "I-save ang QR code bilang picture para i-print o i-post."),
        ("Paano binibilang ang mga sagot",
         "Binibilang ang bawat sagot sa period kung kailan ito ipinadala ng client. Puwedeng pangalanan ng client kung sino ang nag-serve sa kanila, kaya sa section na iyon mapupunta ang score."),
        ("Itama ang naipasang slip",
         "Buksan ang Manage entries para itama o i-archive ang walk-in na sagot na mali ang pagkaka-enter."),
    ],
    "shared": [
        ("Mga ibinahaging materyales",
         "Mga programme, slides, recording at certificate mula sa mga natapos na activity, kapag piniling ibahagi ng mga organizer."),
        ("Magbukas ng activity",
         "Pindutin ang isang activity para makita at ma-download ang mga materyales nito. Kung walang laman ang listahan, wala pang naibabahagi."),
        ("Ilang file",
         "Ang bilang ng mga resource na ibinahagi para sa bawat activity."),
    ],
    "monitor": [
        ("Monitor",
         "Subaybayan kung sino ang nag-register at sino na ang sumagot sa survey, bawat activity."),
        ("Ang mga activity mo",
         "Bawat activity ayon sa yugto nito — paparating, kasalukuyan, at kakatapos lang."),
        ("Buksan para masubaybayan",
         "Makita ang live na bilang ng mga nag-register at ng mga nakatapos na ng CSS."),
    ],
    "encode": [
        ("I-encode ang mga papel na sagot",
         "Piliin ang survey form na tugma sa mga papel na sagot. Itinatala ng paper entry ang naisumiteng feedback; hindi ito gumagawa ng bagong activity."),
        ("Feedback sa walk-in na serbisyo",
         "Gamitin ang nakatakdang walk-in form para sa ARTA service feedback. Tiyaking ito ang survey na ginamit sa papel bago i-encode."),
        ("Hanapin ang tamang activity",
         "Hanapin ang activity o resource person, tingnan ang petsa at uri ng form, saka piliin ang Enter. Kopyahin nang maingat ang mga sagot sa papel at i-save nang isang beses lang ang bawat sagot."),
    ],
    "pulse": [
        ("Itakda ang saklaw at panahon",
         "Limitahan ang lahat sa page na ito sa isang division o panahon — susunod ang lahat ng numero sa ibaba."),
        ("Piliin ang panahon",
         "Ilipat ang vital signs sa iba't ibang kamakailang panahon para makita kung paano ikinukumpara ang kasalukuyan sa nauna."),
        ("Ang tatlong vital sign",
         "Ang mga pangunahing sukatan ng kalidad ng serbisyo, bawat isa may status na kita agad para malaman mo kung ano ang kailangang tutukan."),
        ("Ang mas detalyadong datos",
         "Nasa ilalim ng vitals ang mas buong breakdown, para kapag kailangan mo ang mga numero sa likod ng headline."),
    ],
    "people": [
        ("People",
         "Lahat ng na-rate — staff at resource person — nasa iisang lugar."),
        ("Katayuan ng grupo",
         "Summary card para sa kasalukuyang saklaw: ang kabuuang score at kung saang band ito nabibilang."),
        ("Maghanap ng tao",
         "Maghanap ayon sa pangalan para diretsong mapunta sa profile ng isang tao."),
        ("Tingnan ang mga card",
         "Bawat card ay isang tao — buksan ito para sa buong rating history at coaching notes niya."),
    ],
    "teams": [
        ("Teams",
         "Kumusta ang mga activity ng bawat unit ng organisasyon."),
        ("Isang unit sa isang tingin",
         "Ipinapakita ng bawat card ang score ng unit at ang takbo nito; buksan ang isa para makita ang mga section nito."),
    ],
    "trends": [
        ("Trends",
         "Pagbabago sa paglipas ng panahon — kung paano gumagalaw ang mga numero, hindi lang kung nasaan ito ngayon."),
        ("Piliin ang uri ng survey",
         "Lumipat sa pagitan ng walk-in, activity at resource-person trends."),
        ("Basahin ang chart",
         "May label ang mga axis ng bawat chart at may paliwanag kung paano ito kinukuwenta; itapat ang cursor sa anumang punto para sa eksaktong value at kung paano ito gumalaw."),
    ],
    "participation": [
        ("Participation",
         "Dami, saklaw at mga blind spot — sino ang naaabot, at sino ang hindi."),
        ("Dami sa isang tingin",
         "Pangunahing bilang ng mga sagot at saklaw sa kasalukuyang scope."),
        ("Mga sagot sa paglipas ng panahon",
         "Tingnan kung paano tumataas at bumababa ang participation sa bawat panahon."),
    ],
    "reports": [
        ("Mga opisyal na report",
         "Ito ang mga pormal na ARTA / SERVQUAL output na mababasa mo sa screen o mada-download para isumite."),
        ("Palitan ang uri ng report",
         "Lumipat sa pagitan ng walk-in, activity at resource-person reports."),
        ("Saklaw at panahon",
         "Limitahan ang report sa isang unit at petsa bago ito basahin o i-download."),
    ],
    "verbatims": [
        ("Verbatims",
         "Ang mismong isinulat ng mga sumagot, sa sarili nilang salita."),
        ("I-filter ang pinagmulan",
         "Ipakita lang ang mga comment mula sa walk-in, activity o resource-person feedback."),
        ("Ang mga tema",
         "Maikling buod ng mga paulit-ulit na tema sa lahat ng comment."),
        ("Nagustuhan vs. dapat ayusin",
         "Hinati ang mga comment sa mga nagustuhan ng tao at sa gusto nilang baguhin — lumalabas sa dalawa ang halo-halong comment."),
    ],
    "directory": [
        ("Directory",
         "Ang mga unit, staff at resource person ng organisasyon mo — ang batayan ng pag-grupo sa lahat ng report."),
        ("Isa-isahin ang bawat section",
         "Itakda ang pangalan ng bureau, saka buuin ang mga division, section at tao nang sunod-sunod pababa sa page."),
    ],
}

# tours.WELCOME, step for step.
WELCOME = [
    ("Welcome sa Office Connect",
     "Ang opisina mo sa iisang lugar: wellness break, work arrangement, rooms, travel, supplies, documents at calendar. Ipapakita ng maikling tour na ito kung nasaan ang mga ito."),
    ("Maghanap o magtanong",
     "I-type ang kailangan mo, gaya ng “request supplies” o “who is in today”. Para sa tanong na paano gawin ang isang bagay, piliin ang Help result: ipapakita nito ang hakbang at puwede ka nitong dalhin doon."),
    ("Ang menu",
     "Nasa Wellness, AWA, Office, Travel at Calendar ang mga pang-araw-araw na page. Ang makikita mo lang ay ang puwedeng gamitin ng role mo. Sa phone, pindutin ang ☰ para buksan ito."),
    ("Mga kailangan mong gawin",
     "Dito lumalabas ang mga break na iche-check in, arrangement na ifa-file at request na dedesisyunan. Pindutin ang isang linya para gawin ito. Kapag wala nang laman ang listahan, updated ka na."),
    ("Ang approvals mo",
     "Buksan ang Approvals, sa Wellness o AWA menu, para magdesisyon sa wellness break, work arrangement at room request sa iisang lugar. Sasabihan ang tao sa desisyon mo."),
    ("Para sa mga chief",
     "Nasa Wellness ang team monitoring at late breaks; nasa AWA ang team schedule at ANNEX C. Sakop nito ang mga taong ina-approve mo."),
    ("Para sa Administrative Section",
     "Nasa Office menu ang room requests, meal orders at closures. Nasa Travel menu ang mga papel na rerepasuhin, flags na beberipikahin, claims na tatanggapin at ang pre-audit."),
    ("Administrator",
     "Nasa Administrator menu ang settings, accounts, backups, holidays at usage insights."),
    ("Tulong sa bawat page",
     "Pindutin ang ? (sa phone, nasa ☰ menu) para sa tour ng page na kinaroroonan mo, o buksan ang Help Center para sa lahat ng tour. Nasa parehong lugar din ang Welcome tour para ipakita ulit ang tour na ito."),
]

# tours.WHATS_NEW, by entry id.
WHATS_NEW = {
    "2026-12-23-pickleball-review": ("Tingnan kung paano natapos ang bawat rally",
        "Pagkatapos ng live na singles o doubles, buksan ang Shot coach at i-tap ang Rally review. "
        "Tingnan ang huling tira, desisyon at iskor. Sa doubles, makikita rin kung ilang bola ang napunta sa bawat magkapareha."),
    "2026-12-23-pickleball-private": ("Maghanap ng oras para maglaro ng pickleball",
        "Buksan ang Play time & records sa Live Rivalries. Piliin ninyo ang isa’t isa para makita kung kailan "
        "kayo parehong libre. Puwede mo ring i-sync sa mga device mo ang mga susunod na resulta ng singles at doubles."),
    "2026-12-23-pickleball-weekly": ("Subukan ang lingguhang hamon sa pickleball",
        "Buksan ang Live Rivalries. Mag-unahan kayo ng karibal mo na manalo ng tatlong laban o sumalo kayo "
        "ng kapareha mo ng tatlong malalayong tira. Kapag may umalis sa doubles, i-tap ang Find a fourth "
        "para manatili sa puwesto mo."),
    "2026-12-22-pickleball-partners": ("Maglaro ulit kasama ang kapareha mo",
        "Sa Live Doubles, i-tap ang Partners para makita ang rekord ninyo. Makakakuha kayo ng mga bituin "
        "sa mahahabang rally, pagsalo sa malalayong tira at Sync Drives. Yayain ulit ang kapareha mo kapag nasa Gym siya."),
    "2026-12-21-office-search": ("Hanapin ang mga rekord at deadline mo",
        "I-tap ang magnifier para sa mga shortcut gaya ng Due this week. Maghanap gamit ang pangalan o numero, "
        "pumili ng kategorya o buksan ang Full results. Kung walang tugma, i-tap ang isang salita para hanapin ito."),
    "2026-12-20-pickleball-daily-gauntlet": ("Subukan ang Daily Gauntlet",
        "Sa Training history, pindutin ang Mastery at piliin ang Daily Gauntlet. Pare-pareho ang pitong tira "
        "para sa lahat. Tapusin ito araw-araw para humaba ang streak mo. Ulitin para higitan ang rekord mo ngayon."),
    "2026-12-20-pickleball-music": ("Pakinggan ang ritmo ng rally",
        "Pindutin ang mga slider sa mapa ng Gym at i-on ang Music. Papasok ang tambol sa ikalimang tira "
        "at ang pangalawang himig sa ikasampu. Sa match point, maririnig ang ritmo bago pa ang serve."),
    "2026-12-20-pickleball-gauntlet": ("Subukan ang Mastery Gauntlet",
        "Sa Training history, pindutin ang Mastery at piliin ang Gauntlet. Harapin ang pitong uri ng tira "
        "sa pabago-bagong ayos. Higitan ang rekord mo at makuha ang sagisag na All-Rounder kapag lahat ay Perfect."),
    "2026-12-20-pickleball-mastery": ("Makakuha ng badge sa bawat uri ng tira sa pickleball",
        "Sa Training history, pindutin ang Mastery. Makakuha ng Bronze, Silver o Gold kapag apat "
        "ang Perfect sa isang drill. Kapag lima ang Perfect sa Fast, may bagong sagisag para sa court mo."),
    "2026-12-20-pickleball-adaptive": ("Sanayin ang pinakamahirap mong balik",
        "Buksan ang Training history sa Records. Subukan ang limang tira o magsanay sa pinakamahirap mong ibalik. "
        "Bibilis ang susunod na set kapag apat o lima ang Perfect. Babagal ito kapag isa o wala."),
    "2026-12-20-pickleball-training-history": ("Subaybayan ang pagsasanay sa pickleball",
        "Tapusin ang limang tira at pindutin ang History. Ihambing ang porsiyento ng mga Perfect, "
        "tingnan kung aling mga tira ang mahirap ibalik at alamin ang mga rekord mo. "
        "Makikita rin ang Training history sa Records sa browser na ito."),
    "2026-12-20-pickleball-smart-training": ("Sanayin ang mahihirap na tira",
        "Buksan ang Coach pagkatapos ng laro sa pickleball. Pipili ang Smart training ng limang bola "
        "mula sa mga hindi mo naibalik o nahirapan kang ibalik. Subukan ulit at tingnan kung ilan ang napahusay mo."),
    "2026-12-20-pickleball-practice-shot": ("Sanayin ang pagtira mula sa replay",
        "I-pause ang replay ng pickleball at pindutin ang Practice shot. Ibalik ang parehong bola at "
        "ihambing ang timing at direksiyon sa unang tira. Subukan ulit o bumalik sa replay."),
    "2026-12-20-pickleball-interactive-replays": ("Balikan ang bawat tira sa rally",
        "Pagkatapos ng laro sa pickleball, buksan ang Best rally. Pindutin ang mga arrow para "
        "ihambing ang timing ng mga tira. Puwede mo ring i-pause ang Winning shot para makita kung saan bumagsak ang bola."),
    "2026-12-20-pickleball-live-kitchen": ("Makipaglaro sa Kitchen Battles",
        "Buksan ang Challenge, piliin ang Kitchen at mag-imbita ng kalaro. Salit-salitan mong itira "
        "ang bola sa magkabilang sulok para mapilitan siyang humabol. I-smash ang bola kapag umangat. "
        "Panalo ang unang makaabot sa tatlong puntos."),
    "2026-12-19-pickleball-live-clutch": ("Isang rally lang sa Live Clutch",
        "Buksan ang Challenge, piliin ang Clutch at mag-imbita ng kalaro. Magsisimula kayong tabla sa 4–4 "
        "at makikita ninyong kumikinang ang bola. Isang rally ang magpapasya kung sino ang panalo. "
        "Pindutin ang Clutch rematch para maglaro ulit."),
    "2026-12-19-pickleball-live-rivals": ("Tingnan ang mga nakalaban mo",
        "Pindutin ang level mo, saka piliin ang Rivals → Live rivals. Makikita mo ang rekord mo at ang "
        "huli ninyong limang laban sa browser na ito. Manalo pagkatapos matalo para makabawi."),
    "2026-12-19-pickleball-medals": ("Ipakita ang mga medalya mo",
        "Makakuha ng mga medalya sa live pickleball. Pindutin ang level mo at piliin ang Medal Collection "
        "para makita ang bilang ng mga medalya at pinakamataas mong MVP score. "
        "Pumili ng hanggang dalawang medalya para sa Player Card mo."),
    "2026-12-19-pickleball-match-awards": ("Sino ang MVP?",
        "Pagkatapos ng live singles o doubles, pindutin ang Awards. Tingnan kung sino ang may pinakamaraming "
        "Perfect na tira, pinakamahusay na depensa at pinakamahabang combo. Kahit talo, puwede kang magkapremyo."),
    "2026-12-19-pickleball-round-robin": ("Maglaro ng Round Robin",
        "Sa Challenge → Live Doubles, piliin ang Round Robin. Makakakampi mo ang bawat isa sa tatlong manlalaro. "
        "Ang may pinakamaraming panalo ang kampeon. Kung tabla, ang diperensiya ng puntos ang batayan."),
    "2026-12-19-pickleball-shuffle": ("Manatili sa koponan o magpalit ng kakampi",
        "Pagkatapos ng Live Doubles, pindutin ang Rematch. Tingnan ang bagong tambalan at bumoto sa Keep teams "
        "o Shuffle partners. May 60 segundo kayong magkasundo. Magsisimula ang bagong laro o Showdown "
        "kapag pareho ang pinili ninyong apat."),
    "2026-12-19-pickleball-doubles-showdowns": ("Maglaro ng Doubles Showdown",
        "Sa Challenge → Live Doubles, piliin ang Best of 3 bago sumali sa koponan. "
        "Kasama ang iyong kakampi, manalo sa dalawang laro na tiglimang puntos. "
        "Kapag tabla sa 1–1, magiging kulay ginto ang scoreboard para sa huling laro."),
    "2026-12-19-pickleball-chemistry": ("Magtulungan para sa Sync Drive",
        "Sa Live Doubles, magkasunod na magbalik ng Perfect, isa bawat magkakampi. "
        "Kapag umilaw ang dalawang bar, magiging mas mabilis na Sync Drive ang susunod na maayos na regular na tira ninyo."),
    "2026-12-19-pickleball-live-doubles": ("Magkakampi sa Live Doubles",
        "Sa gym, buksan ang Challenge → Live Doubles. Sumali sa Tide o Flare kasama ang kaibigan mo "
        "at pindutin ang Ready. Kapag lumabas ang Your shot, ikaw ang tatanggap ng bola. "
        "Panalo ang unang koponang maka-limang puntos."),
    "2026-12-19-pickleball-tournament": ("Sumali sa live na paligsahan sa pickleball",
        "Sa gym, buksan ang Challenge → Live Tournament. Apat na manlalaro ang maglalaban sa dalawang "
        "semifinal at isang final. Pindutin ang Ready kapag tinawag ka, panoorin ang ibang laban at "
        "manalo sa final para makuha ang Court Crown."),
    "2026-12-19-pickleball-showdown": ("Maglaro ng best-of-three na Showdown",
        "Sa gym, buksan ang Challenge, pindutin ang Best of 3 at pumili ng kalaban. Unahang maka-limang "
        "puntos sa bawat laro. Manalo sa dalawang laro para maiangat ang tropeo. Kapag tabla sa 1–1, "
        "magiging kulay ginto ang scoreboard para sa huling laro."),
    "2026-12-19-pickleball-cards": ("Gumawa ng Player Card para sa pickleball",
        "Sa gym, pindutin ang level mo at buksan ang Player Card sa Records. Pumili ng kulay, palayaw na "
        "nakuha mo at tropeo. Kapag pinili mong ibahagi ang card, ang inimbitahan mo lang ang makakakita nito. "
        "Puwede mo ring isama ang mga rekord mo."),
    "2026-12-18-pickleball-victory": ("Ipagdiwang ang panalo mo sa pickleball",
        "Manalo sa gym para makita kung paano magdiwang ang kasama mo. Kapag nanalo ka matapos mahuli "
        "nang dalawa o higit pang puntos, may comeback banner ka. Manalo sa Cup o manguna sa League "
        "para maiangat ang tropeo."),
    "2026-12-18-pickleball-trophy-room": ("Tingnan ang iyong mga tropeo sa pickleball",
        "Sa gym, pindutin ang level mo at buksan ang Trophy Room sa Records. Pumili ng tropeo para makita "
        "kung paano ito makukuha o i-pin ang paborito mo. Nasa account mo ang mga medalya sa Daily Boss "
        "at Weekly Championships. Sa browser na ito lang naka-save ang iba pang parangal at pin."),
    "2026-12-18-garden-office": ("Libutin ang bagong Office",
        "Buksan ang Places at piliin ang Water para makita ang dispenser sa tabi ng refrigerator sa pantry. "
        "Sa Places → Studio, puwede mong baguhin ang ilaw, mga dekorasyon at gamit sa mesa mo. Buksan ang Reception para sa balita at mga puntos ngayong linggo."),
    "2026-12-18-pickleball-weekly": ("Sumali sa Weekly Championships",
        "Sa gym, buksan ang Daily → Weekly Championships. Ang pinakamataas mong iskor sa Daily Boss bawat "
        "araw ang bibilangin. Makakuha ng 20, 60 o 100 puntos sa isang linggo para sa Dusk, Polar o Sunburst. "
        "Tuwing Lunes magsisimula ang bagong linggo. Sa iyo pa rin ang mga court na nakuha mo."),
    "2026-12-18-pickleball-daily-boss": ("Harapin ang boss ng araw sa pickleball",
        "Sa gym, buksan ang Daily → Daily Boss Challenge. Pareho ang boss at walong tira para sa lahat. "
        "Tamaan ang mga target sa tamang oras para makakuha ng medalya. Makikita ang pinakamataas mong iskor "
        "sa leaderboard sa pangalan ng kasama mo."),
    "2026-12-18-pickleball-coop-boss-rush": ("Talunin ang tatlong boss kasama ang kapareha mo",
        "Sa gym, buksan ang Challenge → Co-op Boss Rush. Paghahatian ninyo ang tatlong buhay laban kina "
        "Ember, Pip at Astra. Kapag natalo ninyo silang lahat, makukuha ninyo ang Trinity court sa "
        "kani-kanya ninyong browser."),
    "2026-12-18-pickleball-coop-boss": ("Pagtulungan ninyong talunin si Ember",
        "Sa gym, buksan ang Challenge → Co-op Boss Battle. Salitan kayo ng kapareha mo sa pagsalo ng bola. "
        "Tatlo ang buhay ninyong dalawa. Doble ang pinsala ng bawat Perfect na tira. "
        "Bumibilis ang mga atake ni Ember habang nababawasan ang lakas niya."),
    "2026-12-18-pickleball-coop-target-rush": ("Magtulungan sa Co-op Target Rush",
        "Sa gym, buksan ang Challenge at mag-imbita ng kapareha sa Co-op Target Rush. Sa loob ng 60 segundo, "
        "salitan ninyong tamaan ang mga kumikinang na target para dumami nang hanggang limang beses ang puntos "
        "at mahigitan ang rekord ninyong dalawa."),
    "2026-12-18-pickleball-team-sync": ("Ituloy ang rally sa tulong ng Team Sync",
        "Sa Co-op Rally Challenge sa gym, magpalitan kayo ng apat na sunod-sunod na Perfect na tira. "
        "Kapag may pumalya sa susunod, awtomatikong ibabalik ng inyong kalasag ang bola para tuloy ang rally."),
    "2026-12-18-pickleball-coop-rally": ("Pahabain ang rally nang magkasama",
        "Sa gym, buksan ang Challenge at piliin ang Co-op Rally Challenge. Mag-imbita ng katrabaho. "
        "May tatlo kayong buhay para higitan ang rekord ng kuwarto. Kapag umabot sa 20 ang balik ng bola "
        "sa isang rally, magkakaroon ito ng buntot na kulay bahaghari."),
    "2026-12-18-pickleball-king-of-the-court": ("Gaano katagal mong kayang ipagtanggol ang korona?",
        "Sa gym, buksan ang Challenge at piliin ang King of the Court, o pindutin ang Queue habang nanonood. "
        "Pindutin ang Ready sa loob ng 20 segundo pagdating ng turno mo. Ang unang maka-limang puntos "
        "ang haharap sa susunod na kalaban."),
    "2026-12-18-pickleball-boss-rush": ("Tatlong boss, tatlong buhay",
        "Sa gym, buksan ang Cup, pagkatapos ay piliin ang Bosses at Boss Rush. Umiskor ng tig-tatlong puntos "
        "laban kina Ember, Pip at Astra sa iisang laro para mabuksan ang Eclipse court."),
    "2026-12-18-pickleball-signature-lab": ("Sanayin ang tatlong espesyal na tira",
        "Sa gym, buksan ang Practice at piliin ang Signature Lab. Tumira gamit ang punong bituin, "
        "pagkatapos ay saluhin ang Comet, Frost o Orbit. Makakuha ng medalya sa bawat uri ng tira."),
    "2026-12-18-pickleball-signature-shots": ("Punuin ang bituin para sa espesyal na tira",
        "Sa singles sa gym, napupuno ang bituin sa mga Perfect na tira at mahahabang rally. "
        "Kapag puno na, pindutin ang bituin at pumili ng direksiyon para sa Comet. "
        "Piliin ang Dink para sa Frost o Lob para sa pakurbang Orbit."),
    "2026-12-18-pickleball-doubles-cup": ("Magtambal sa Doubles Cup",
        "Sa gym, pindutin ang antas sa itaas ng Play solo. Piliin ang Doubles at saka ang Doubles Cup. "
        "Sa bawat ikatlong assist, titira ang kapareha mo sa bakanteng sulok. "
        "Manalo nang tatlong sunod na laban para makuha ang tropeo."),
    "2026-12-18-pickleball-league": ("Umakyat sa Pickleball League",
        "Sa gym, piliin ang Cup at saka ang League. Labanan nang tig-isang beses ang walong kalaban bawat season. "
        "Pumasok sa unang dalawa para umakyat ng dibisyon. Kapag nagkampeon ka, may bago kang disenyo ng court."),
    "2026-12-18-pickleball-rally-retry": ("Subukan ulit ang huling puntos",
        "Kapag natalo ka sa solo sa gym, pindutin ang Retry rally. Pareho ang unang serve. "
        "Subukan ang ibang tira para maibalik ang bolang hindi mo nasalo o makuha ang puntos. "
        "Hindi magbabago ang rekord ng laban."),
    "2026-12-18-pickleball-kitchen-battles": ("Manalo sa harap ng net",
        "Sa Practice sa gym, piliin ang Kitchen Battles. Mag-dink sa isang sulok, tapos sa kabila. "
        "Kapag umangat ang bola, i-smash sa bakanteng sulok. Panalo ang unang maka-3 puntos."),
    "2026-12-18-pickleball-spin-master": ("Kaya mo bang talunin si Spin Master?",
        "Sa gym, pindutin ang antas sa itaas ng Play solo at piliin si Spin Master. "
        "Pagpalit-palitin ang puntirya at ikot ng bola para hindi niya mahulaan ang tira mo. "
        "Kapag natalo ka, puwede kang pumunta sa Spin Lab mula sa Shot Coach."),
    "2026-12-18-pickleball-spin-lab": ("Matutong sumagot sa bolang may ikot",
        "Sa Practice sa gym, piliin ang Spin Lab. May gabay sa unang tatlong tira, tapos halo-halo ang susunod na lima. "
        "Piliin ang tamang sagot at itutok sa may markang sulok. Makakakuha ka ng hanggang 24 XP kung Good o mas mahusay ang tiyempo."),
    "2026-12-18-pickleball-spin": ("Lagyan ng ikot ang susunod mong tira",
        "Sa pickleball, pindutin ang Spin bago pumili ng direksiyon. Subukan ang Topspin para sa mabilis na "
        "talbog, Backspin para sa mahinang dink o Sidespin para kumurba ang bola. Pinakamalakas ang ikot kapag Perfect ang tama."),
    "2026-12-18-pickleball-frenzy": ("Kaya mo bang maka-3,000 puntos sa Rally Frenzy?",
        "Buksan ang Practice sa gym at subukan ang Rally Frenzy. May 12 target sa tatlong round. "
        "Lumiliit ang target at kailangan ng mas eksaktong tiyempo. Doble ang puntos sa bawat ikaapat na tira."),
    "2026-12-18-travel-processing-videos": ("Mga video para sa travel processing",
        "Isang-minutong video, sa English at Filipino, tungkol sa pag-review ng travel papers, pag-verify ng flags, pagtanggap ng papers at pre-audit bago ang FMS. Hanapin sa ? sa mga page na iyon, o sa Help → Tutorial videos."),
    "2026-12-18-pickleball-doubles": ("Maglaro ng pickleball kasama ang alaga mo",
        "Sa match setup, pindutin ang Doubles. Pumili ng panig at harapin sina Ember at Astra. "
        "Babantayan ng kakampi mo ang kabilang panig at masasalo niya ang isang mintis mo sa gitna sa bawat puntos."),
    "2026-12-18-pickleball-workshop": ("Piliin ang estilo ng mga tira mo sa pickleball",
        "Pindutin ang level mo sa gym at buksan ang Paddle Workshop. Subukan ang Volt na paddle, pumili ng "
        "kulay ng bakas ng bola at epekto sa bawat palo. Kasama sa bilang ang mga dati mong rekord."),
    "2026-12-18-pickleball-bosses": ("Kaya mo bang talunin ang tatlong boss sa pickleball?",
        "Buksan ang Gym Cup at pindutin ang Bosses. Bantayan ang drive ni Ember, dink ni Pip at lob ni Astra. "
        "Bibilis ang boss kapag may umabot sa 2 at 4 na puntos. Manalo para makakuha ng bagong court."),
    "2026-12-18-pickleball-survival": ("Hanggang saan ang kaya mo sa Survival?",
        "Buksan ang Practice sa gym at pindutin ang Survival. May tatlo kang buhay. Bumibilis ang kalaban "
        "sa bawat balik mo ng bola. Makakakuha ka ng dagdag na buhay sa limang sunod na Perfect na tira."),
    "2026-12-18-target-rush": ("Ilang target ang matatamaan mo sa loob ng 60 segundo?",
        "Buksan ang Practice sa gym at pindutin ang Target Rush. Sunod-sunurin ang tama para umabot sa limang "
        "beses ang puntos. Doble ang puntos sa gintong target. Tapusin ang isang minuto para maitala ang rekord mo."),
    "2026-12-18-pickleball-combos": ("Gaano katagal ang Perfect combo mo?",
        "Magsisimula ang combo sa dalawang sunod na Perfect na tira. Nagbabago ang badge habang humahaba "
        "ang combo mo. Tapusin ang laro at pindutin ang level mo para makita ang rekord mo."),
    "2026-12-17-pickleball-clutch": ("Kaya mo bang bumawi mula sa 0–4?",
        "Pindutin ang Clutch sa gym. Laruin ang huling puntos o bumawi sa limang sunod na puntos. "
        "Makakakuha ka ng bituin sa bawat hamon at antas ng hirap na mapapanalo mo."),
    "2026-12-17-pickleball-rivals": ("Makipagrematch sa pickleball",
        "Pindutin ang Rivals pagkatapos ng solo match o sa ilalim ng level mo. Tingnan ang huli mong "
        "limang iskor at bumawi sa parehong kalaban sa parehong antas ng hirap."),
    "2026-12-17-pickleball-coach": ("Tingnan ang timing ng mga tira mo sa pickleball",
        "Pindutin ang Coach pagkatapos ng laban o drill. Tingnan kung saan ka tumira, suriin ang huli mong "
        "anim na balik at subukan ang inirerekomendang drill."),
    "2026-12-17-pickleball-cup": ("Sumali sa Gym Cup",
        "Pindutin ang Cup sa gym. Talunin ang tatlong magkasunod na kalaban para manalo ng tropeo. "
        "Subukan ang apat na antas ng hirap. Puwede mong ituloy ang susunod na laban sa browser na ito."),
    "2026-12-17-pickleball-daily": ("Mga hamon sa pickleball araw-araw",
        "Pindutin ang Daily sa gym. Tapusin ang kahit isang hamon para magpatuloy ang streak mo "
        "o kumpletuhin ang tatlo para sa 45 bonus XP. May mga bagong hamon tuwing hatinggabi, ayon sa oras ng opisina."),
    "2026-12-17-pickleball-progress": ("Mag-level up sa pickleball",
        "Pindutin ang tropeo sa gym para makita ang mga rekord mo at magpalit ng court. "
        "Talunin ang anim na kalaban para makuha ang Gold court. Sa browser na ito lang mase-save ang progreso mo."),
    "2026-12-17-pickleball-opponents": ("Anim na bagong kalaban sa pickleball",
        "Sa gym, pindutin ang level sa itaas ng Play solo. Saluhin ang malalakas na tira ng Banger, "
        "patagalin ang rally laban sa Wall o mag-lob laban sa Dink Master. Ikaw ang pipili ng hirap ng laro."),
    "2026-12-17-supplies-video": ("Video: pag-request ng supplies",
        "Isang-minutong video, sa English at Filipino, tungkol sa pag-request ng office supplies at pagsubaybay sa mga request mo. Hanapin sa ? sa Supplies page, o sa Help → Tutorial videos."),
    "2026-12-17-more-videos": ("Mga video: Home, Documents, Advisories at meals",
        "Apat pang isang-minutong video, sa English at Filipino: paglibot sa Home, Documents, mga office advisory at pag-request ng meals. Hanapin sa ? sa mga page na iyon, o sa Help → Tutorial videos."),
    "2026-12-17-manager-videos": ("Mga video para sa mga chief",
        "Isang-minutong video, sa English at Filipino, tungkol sa Approvals, team schedule at ANNEX C, at pagsubaybay sa wellness ng team. Hanapin sa ? sa mga page na iyon, o sa Help → Tutorial videos."),
    "2026-12-17-room-travel-videos": ("Mga video: conference room at travel claim",
        "Dalawa pang isang-minutong video, sa English at Filipino: pag-reserve ng conference room at pag-file ng travel claim. Hanapin sa ? sa mga page na iyon, o sa Help → Tutorial videos."),
    "2026-12-17-filipino-tours": ("Mga tour sa Filipino, at listahan ng mga salita",
        "Puwede nang basahin sa Filipino ang bawat tour at guide: pindutin ang ? at piliin ang Mga tour sa Filipino, o ang Filipino sa tour card. Ipinapaliwanag din ng Help Center ang mga salitang gaya ng ANNEX C at CWW."),
    "2026-12-16-tutorial-videos": ("Maiikling video, sa English at Filipino",
        "Manood ng isang minutong video tungkol sa pag-file ng work arrangement, pag-request ng wellness break o paggamit ng calendar. Makikita ang mga ito sa ? ng mga page na iyon, o sa Help → Tutorial videos."),
    "2026-12-16-welcome-tour": ("Welcome tour, kahit kailan",
        "May maikling tour na ng Home para sa mga bagong account. Ulitin ito kahit kailan mo gusto: pindutin ang ? (sa phone, nasa ☰ menu) at piliin ang Welcome tour."),
    "2026-12-16-search-show-me": ("Itanong sa search kung paano gawin ang isang bagay",
        "Mag-type ng tanong gaya ng “how do I request supplies”. Ipapakita ng Help result ang hakbang na sumasagot dito, at bubuksan doon mismo ang tour ng page."),
    "2026-12-16-page-tours": ("May tour sa bawat page",
        "May maikling tour na ang calendar, work arrangement, wellness, rooms, meals, travel, documents, supplies at iba pa. Pindutin ang ? sa itaas at piliin ang Take a tour of this page."),
}
