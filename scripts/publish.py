import json
import os
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

ITUNES_NS = "http://www.itunes.com/dtds/podcast-1.0.dtd"
ATOM_NS = "http://www.w3.org/2005/Atom"
ET.register_namespace("itunes", ITUNES_NS)
ET.register_namespace("atom", ATOM_NS)

QUEUE_FILE = "queue.json"
LANG_MAP = {
    "zh-hk": "zh-hk.xml",
    "zh-tw": "zh-tw.xml",
    "en": "en.xml",
}


def parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def add_episode_to_xml(xml_path: str, ep: dict) -> bool:
    if not os.path.exists(xml_path):
        print(f"Skip missing XML: {xml_path}")
        return False

    tree = ET.parse(xml_path)
    root = tree.getroot()
    channel = root.find("channel")
    if channel is None:
        return False

    existing_guids = {
        (g.text or "").strip() for g in channel.findall("item/guid")
    }
    if ep["guid"] in existing_guids:
        return True

    item = ET.Element("item")
    ET.SubElement(item, "title").text = ep["title"]
    ET.SubElement(item, "description").text = ep.get("description", "")
    ET.SubElement(
        item,
        "enclosure",
        {
            "url": ep["mp3_url"],
            "length": str(ep.get("length", "0")),
            "type": "audio/mpeg",
        },
    )
    ET.SubElement(item, "guid", {"isPermaLink": "false"}).text = ep["guid"]
    ET.SubElement(item, "pubDate").text = ep["pubDate"]
    if ep.get("duration"):
        ET.SubElement(item, f"{{{ITUNES_NS}}}duration").text = ep["duration"]

    channel.append(item)
    ET.indent(tree, space="  ")
    tree.write(xml_path, encoding="utf-8", xml_declaration=True)
    return True


def main():
    if not os.path.exists(QUEUE_FILE):
        return

    with open(QUEUE_FILE, "r", encoding="utf-8") as f:
        queue = json.load(f)

    now = datetime.now(timezone.utc)
    changed = False

    for ep in queue:
        if ep.get("published"):
            continue
        publish_at = parse_dt(ep["publish_at"])
        if publish_at <= now:
            xml_path = LANG_MAP.get(ep.get("lang"))
            if xml_path and add_episode_to_xml(xml_path, ep):
                ep["published"] = True
                changed = True
                print(f"Published {ep['guid']} -> {xml_path}")

    if changed:
        with open(QUEUE_FILE, "w", encoding="utf-8") as f:
            json.dump(queue, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
