"""Copy original note XML and its relationships without editing its text or runs."""
import io
import zipfile
from pptx import Presentation
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.opc.constants import RELATIONSHIP_TYPE as RT


def copy_notes(data, source_index, target_slide, prefix):
    source = Presentation(io.BytesIO(data)).slides[source_index]
    if not source.has_notes_slide:
        return
    package = target_slide.part.package
    copied = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        def clone(part):
            if part == source.part:
                return target_slide.part
            if part.partname in copied:
                return copied[part.partname]
            # Keep dependency names unique across imported decks and pages.
            name = PackURI('/ppt/preserved_notes/' + prefix + str(part.partname))
            result = Part(name, part.content_type, package, archive.read(str(part.partname).lstrip('/')))
            copied[part.partname] = result
            for rel in part.rels.values():
                target = rel.target_ref if rel.is_external else clone(rel.target_part)
                # Original XML refers to these exact relationship IDs.
                from pptx.opc.package import _Relationship
                result.rels._rels[rel.rId] = _Relationship(result.partname.baseURI, rel.rId,
                    rel.reltype, "External" if rel.is_external else "Internal", target)
            return result
        target_slide.part.relate_to(clone(source.notes_slide.part), RT.NOTES_SLIDE)
