import os
from datetime import datetime

from splent_framework.seeders.BaseSeeder import BaseSeeder
from splent_framework.utils.text import slugify

from splent_io.splent_feature_events.models import Event

try:
    from splent_io.splent_feature_media.services import MediaService
except ImportError:
    MediaService = None


def _slug(value: str) -> str:
    return slugify(value)


def _seed_image(filename, title=""):
    if MediaService is None:
        return ""
    path = os.path.join(os.path.dirname(__file__), "seed_media", filename)
    item = MediaService().import_from_file(
        path, title=title, source_key="seed://events/" + filename
    )
    return item.url


# The real InnoSoft Days XIII programme (3-6 November 2025), exported from
# innosoftdays.com. One entry per distinct activity, in chronological order;
# activities with several passes carry the first slot here and mention the
# other passes in the description. Datetimes are naive Europe/Madrid local
# times, exactly as the old site showed them. "poster" names a file bundled
# in seed_media/ (only the 13 Events-page activities had posters exported).
#
# Editorial fixes over the export, where the old site contradicted itself.
# CaixaBank Tech uses the ES-corrected slot 11:30-12:30 (the EN page said
# 9:30-12:30, double-booking room A4.33 with eSports Minecraft). The Escape
# Room uses the EN-specific rooms A2.12 and A2.15 (the ES page showed "AS45"
# for both sessions). The online TFT tournament keeps the ES end time 20:30,
# coherent with the other online evenings (the EN page claimed 16:00-16:30).
# The Manuel Carranza talk has no end time anywhere, so ends_at stays None.
EVENTS = [
    {
        "title": "eSports - TFT",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 3, 16, 0),
        "ends_at": datetime(2025, 11, 3, 20, 30),
        "room": "Online",
        "summary": "Online TFT tournament that opens the eSports week.",
    },
    {
        "title": "Opening Ceremony",
        "kind": "ceremony",
        "starts_at": datetime(2025, 11, 4, 8, 30),
        "ends_at": datetime(2025, 11, 4, 9, 30),
        "room": "A2.16",
        "summary": "Welcome session that kicks off InnoSoft Days XIII.",
        "description": "<p>The Opening Ceremony will kick off InnoSoft Days "
        "with a welcome session. Speakers will be introduced, and an "
        "overview of the topics driving this edition, focused on "
        "technological innovation, will be presented.</p>",
        "poster": "opening-ceremony.jpg",
    },
    {
        "title": "Manuel Carranza - Artificial Vision and Autonomous Driving",
        "kind": "talk",
        "starts_at": datetime(2025, 11, 4, 8, 30),
        "ends_at": None,
        "room": "A2.16",
        "speaker": "Manuel Carranza",
        "summary": "Guest talk on artificial vision and autonomous driving.",
        "description": "<p>Manuel Carranza joins the Opening Ceremony "
        "session to talk about artificial vision and autonomous "
        "driving.</p>",
        "poster": "manuel-carranza.jpg",
    },
    {
        "title": "NTT Data - AI use in Cybersecurity",
        "kind": "workshop",
        "starts_at": datetime(2025, 11, 4, 9, 30),
        "ends_at": datetime(2025, 11, 4, 10, 30),
        "room": "A2.16",
        "speaker": "José Carlos Moral Cuevas (NTT Data)",
        "summary": "Workshop on AI tools for code analysis and protection.",
        "description": "<p>Led by José Carlos Moral Cuevas, a security "
        "expert at NTT Data, this workshop will cover the use of artificial "
        "intelligence based tools for code analysis and protection.</p>",
        "poster": "ntt-data-cybersecurity.jpg",
    },
    {
        "title": "Tournament - RogueLikes",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 4, 9, 30),
        "ends_at": datetime(2025, 11, 4, 12, 30),
        "room": "A0.30",
        "summary": "Roguelike games tournament across both in-person days.",
        "description": "<p>The tournament is played across the two "
        "in-person days. The first round runs on Tuesday 4 November from "
        "9:30 to 12:30 in room A0.30, and the closing round takes place on "
        "Thursday 6 November from 17:30 to 19:00 in room A4.33.</p>",
    },
    {
        "title": "eSports - Smash",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 4, 9, 30),
        "ends_at": datetime(2025, 11, 4, 12, 30),
        "room": "A4.32",
        "summary": "Smash tournament during the Tuesday morning activities.",
    },
    {
        "title": "Escape Room - Grace's Enigma",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 4, 9, 30),
        "ends_at": datetime(2025, 11, 4, 12, 30),
        "room": "A2.12",
        "summary": "A software themed escape room in two Tuesday sessions.",
        "description": "<p>Grace's Enigma runs in two sessions on Tuesday "
        "4 November, from 9:30 to 12:30 in room A2.12 and from 15:30 to "
        "17:30 in room A2.15.</p>",
    },
    {
        "title": "Pablo Reina - Time Series Forecasting",
        "kind": "talk",
        "starts_at": datetime(2025, 11, 4, 10, 0),
        "ends_at": datetime(2025, 11, 4, 11, 0),
        "room": "A4.30",
        "speaker": "Pablo Reina Jiménez (Universidad de Sevilla)",
        "summary": "How to analyze and anticipate the evolution of data over time.",
        "description": "<p>Pablo Reina will explain how to analyze and "
        "anticipate the evolution of data over time. Practical examples "
        "and real-world applications from various fields will be "
        "presented, combining theory with modern data analysis tools.</p>",
        "poster": "pablo-reina-time-series.png",
    },
    {
        "title": "Pedro Almagro - Relational Machine Learning",
        "kind": "workshop",
        "starts_at": datetime(2025, 11, 4, 11, 30),
        "ends_at": datetime(2025, 11, 4, 12, 30),
        "room": "A4.30",
        "speaker": "Pedro Almagro Blanco (Universidad de Sevilla)",
        "summary": "Fundamentals and applications of relational machine learning.",
        "description": "<p>Pedro Almagro Blanco, professor at the "
        "University of Seville specializing in artificial intelligence, "
        "will lead a workshop on the fundamentals and applications of "
        "relational machine learning.</p>",
        "poster": "pedro-almagro-relational-ml.png",
    },
    {
        "title": "Pablo Reina - Introduction to AI in Images",
        "kind": "talk",
        "starts_at": datetime(2025, 11, 4, 15, 30),
        "ends_at": datetime(2025, 11, 4, 16, 30),
        "room": "F1.30",
        "speaker": "Pablo Reina Jiménez (Universidad de Sevilla)",
        "summary": "Principles of AI applied to image classification.",
        "description": "<p>Pablo Reina Jiménez, lecturer and researcher at "
        "the University of Seville, will present the principles of "
        "artificial intelligence applied to image classification.</p>",
        "poster": "pablo-reina-ai-in-images.jpg",
    },
    {
        "title": "Game Jam",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 4, 15, 30),
        "ends_at": datetime(2025, 11, 4, 17, 30),
        "room": "F1.31",
        "summary": "Game creation jam with sessions on Tuesday and Thursday.",
        "description": "<p>The Game Jam meets twice, on Tuesday 4 November "
        "from 15:30 to 17:30 in room F1.31 and on Thursday 6 November from "
        "10:30 to 12:30 in room I2.31.</p>",
    },
    {
        "title": "Indra - AI from Corporate Impact to Responsible Governance",
        "kind": "talk",
        "starts_at": datetime(2025, 11, 4, 16, 30),
        "ends_at": datetime(2025, 11, 4, 17, 30),
        "room": "A2.16",
        "speaker": "Jorge Martos (Indra)",
        "summary": "How AI is transforming business and the ethical "
        "challenges it brings.",
        "description": "<p>Jorge Martos will analyze how artificial "
        "intelligence is transforming the business world and the ethical "
        "challenges it entails. The talk will highlight the importance of "
        "responsible and regulated use, balancing innovation, efficiency, "
        "and social responsibility.</p>",
        "poster": "indra-responsible-ai.jpg",
    },
    {
        "title": "Equality Committee - Diversity, Equality and Respect",
        "kind": "talk",
        "starts_at": datetime(2025, 11, 4, 16, 30),
        "ends_at": datetime(2025, 11, 4, 17, 30),
        "room": "F1.30",
        "summary": "A session on diversity, equality and respect hosted by "
        "the Equality Committee.",
        "poster": "equality-committee.jpg",
    },
    {
        "title": "eSports - LoL",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 4, 17, 0),
        "ends_at": datetime(2025, 11, 4, 20, 30),
        "room": "Online",
        "summary": "Online LoL tournament played over two evenings.",
        "description": "<p>Played online over two evenings. Quarterfinals "
        "as best of one on Tuesday 4 November from 17:00 to 20:30, then "
        "semifinals and the final as best of three on Wednesday 5 November "
        "from 17:00 to 20:30.</p>",
    },
    {
        "title": "Gymkhana - Social Inequality",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 4, 17, 30),
        "ends_at": None,
        "room": "ETSII's Concierge",
        "summary": "A gymkhana about social inequality starting at the "
        "ETSII concierge.",
    },
    {
        "title": "eSports - Pokemon",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 6, 8, 30),
        "ends_at": datetime(2025, 11, 6, 10, 30),
        "room": "H0.12",
        "summary": "Pokemon tournament with a morning stage and an evening final.",
        "description": "<p>The group stage runs on Thursday 6 November "
        "from 8:30 to 10:30 in room H0.12. The final is played the same "
        "day from 17:30 to 19:00 in room H1.10.</p>",
    },
    {
        "title": "Pablo Dávila - The MCP Protocol",
        "kind": "workshop",
        "starts_at": datetime(2025, 11, 6, 9, 0),
        "ends_at": datetime(2025, 11, 6, 10, 0),
        "room": "I2.31",
        "speaker": "Pablo Dávila Herrero",
        "summary": "Hands-on workshop on the fundamentals and uses of the "
        "MCP protocol.",
        "description": "<p>In this workshop, Pablo Dávila Herrero will "
        "provide a hands-on explanation of the fundamentals and uses of "
        "the MCP protocol, highlighting its applications in programming "
        "and communication between systems.</p>",
        "poster": "pablo-davila-mcp.jpg",
    },
    {
        "title": "eSports - Minecraft",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 6, 9, 30),
        "ends_at": datetime(2025, 11, 6, 12, 30),
        "room": "A4.33",
        "summary": "Minecraft tournament during the Thursday morning activities.",
    },
    {
        "title": "Andreas Zeller - New Ways to Test Software using AI",
        "kind": "talk",
        "starts_at": datetime(2025, 11, 6, 10, 30),
        "ends_at": datetime(2025, 11, 6, 11, 30),
        "room": "Salón de Grados",
        "speaker": "Andreas Zeller (CISPA Helmholtz Center / Saarland University)",
        "summary": "Keynote on new ways to test software using AI.",
        "description": "<p>Andreas Zeller is a faculty member at the CISPA "
        "Helmholtz Center for Information Security and a Professor of "
        "Software Engineering at Saarland University, Germany. There, "
        "Zeller leads a globally recognized research group on Software "
        "Engineering and Automated Testing.</p>"
        "<p>His research on automated debugging, mining software archives, "
        "specification mining, and security testing has had a major impact "
        "both in academia and in the software industry, as evidenced by "
        "the numerous international awards he has received. Zeller is a "
        "distinguished member of the ACM (ACM Fellow), holds an ACM "
        "SIGSOFT Outstanding Research Award, and has received two ERC "
        "Advanced Grants, among the most competitive research fundings in "
        "Europe for individual researchers.</p>"
        "<p>Currently, he and his team are developing cutting-edge "
        "projects in the field of software testing. Among his team members "
        "is José Antonio Zamudio, a former ETSII student and now a PhD "
        "candidate under Zeller's supervision.</p>"
        "<p>Zeller also gives two related talks at the doctoral programme "
        'of the University of Seville, <a href="https://www.'
        'doctoradoinformatica.us.es/language-based-software-testing/">'
        "Language-Based Software Testing</a> on Thursday 6 and "
        '<a href="https://www.doctoradoinformatica.us.es/winning-two-erc-'
        'grants-in-a-row-insights-and-experiences/">Winning Two ERC Grants '
        "in a Row, Insights and Experiences</a> on Friday 7.</p>",
        "poster": "andreas-zeller.png",
        "link": "https://andreas-zeller.info/",
    },
    {
        "title": "The Sustainable Challenge",
        "kind": "competition",
        "starts_at": datetime(2025, 11, 6, 10, 30),
        "ends_at": datetime(2025, 11, 6, 12, 30),
        "room": "A0.11",
        "summary": "A team challenge around sustainability.",
    },
    {
        "title": "CaixaBank Tech - QA in the Financial world",
        "kind": "talk",
        "starts_at": datetime(2025, 11, 6, 11, 30),
        "ends_at": datetime(2025, 11, 6, 12, 30),
        "room": "A4.33",
        "speaker": "Mario Jiménez Calderón (CaixaBank Tech)",
        "summary": "Why quality assurance matters in banking systems.",
        "description": "<p>The session will address the importance of "
        "quality assurance in the technological environments of the "
        "financial sector. Mario Jiménez Calderón, from CaixaBank Tech, "
        "will explain how testing processes help ensure the reliability, "
        "security, and efficiency of banking systems.</p>",
        "poster": "caixabank-tech-qa.jpg",
    },
    {
        "title": "A Talk with Rebeca",
        "kind": "talk",
        "starts_at": datetime(2025, 11, 6, 17, 30),
        "ends_at": datetime(2025, 11, 6, 18, 30),
        "room": "A1.16",
        "speaker": "Rebeca Sarai González Guerra",
        "summary": "Turning curiosity into a career with impact in AI.",
        "description": "<p>An inspiring conversation with Rebeca Sarai "
        "González Guerra on how to turn curiosity into a career that "
        "makes an impact in the world of artificial intelligence.</p>",
        "poster": "a-talk-with-rebeca.jpg",
    },
    {
        "title": "Closing Ceremony",
        "kind": "ceremony",
        "starts_at": datetime(2025, 11, 6, 19, 0),
        "ends_at": datetime(2025, 11, 6, 19, 30),
        "room": "A1.16",
        "summary": "Awards for the winning teams and farewell to this edition.",
        "description": "<p>The InnoSoft Days will end by honoring the "
        "creativity and dedication of all participants. During the event, "
        "awards will be handed out to the winning teams in an atmosphere "
        "full of enthusiasm and innovation.</p>",
        "poster": "closing-ceremony.jpg",
    },
]


class EventsSeeder(BaseSeeder):
    def run(self):
        objs = []
        for i, e in enumerate(EVENTS, start=1):
            objs.append(
                Event(
                    title=e["title"],
                    slug=_slug(e["title"]),
                    kind=e["kind"],
                    summary=e.get("summary", ""),
                    description=e.get("description", ""),
                    speaker=e.get("speaker", ""),
                    room=e.get("room", ""),
                    starts_at=e["starts_at"],
                    ends_at=e.get("ends_at"),
                    image=_seed_image(e["poster"], title=e["title"])
                    if e.get("poster")
                    else "",
                    link=e.get("link", ""),
                    order=i,
                    published=True,
                )
            )
        self.seed(objs)
