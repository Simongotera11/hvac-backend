"""Create a parallel PDF-only index, page extraction skillset, and scheduled indexer."""
import os

import requests

NAME = "hvac-manual-pages-v1"
SECTION = "/document/text_sections/*"
index = {"name": NAME, "fields": [
    {"name": "id", "type": "Edm.String", "key": True, "analyzer": "keyword", "searchable": True},
    {"name": "parent_id", "type": "Edm.String", "filterable": True},
    {"name": "content", "type": "Edm.String", "searchable": True},
    {"name": "metadata_storage_path", "type": "Edm.String", "searchable": False},
    {"name": "metadata_storage_name", "type": "Edm.String", "searchable": False},
    {"name": "page", "type": "Edm.Int32", "filterable": True},
]}
skillset = {"name": NAME, "skills": [{
    "@odata.type": "#Microsoft.Skills.Util.DocumentIntelligenceLayoutSkill",
    "context": "/document", "outputMode": "oneToMany", "outputFormat": "text",
    "extractionOptions": ["locationMetadata"],
    "chunkingProperties": {"unit": "characters", "maximumLength": 1800, "overlapLength": 200},
    "inputs": [{"name": "file_data", "source": "/document/file_data"}],
    "outputs": [{"name": "text_sections", "targetName": "text_sections"}],
}], "indexProjections": {"selectors": [{
    "targetIndexName": NAME, "parentKeyFieldName": "parent_id", "sourceContext": SECTION,
    "mappings": [{"name": "content", "source": SECTION + "/content"},
                 {"name": "page", "source": SECTION + "/locationMetadata/pageNumber"},
                 {"name": "metadata_storage_path", "source": "/document/metadata_storage_path"},
                 {"name": "metadata_storage_name", "source": "/document/metadata_storage_name"}],
}], "parameters": {"projectionMode": "skipIndexingParentDocuments"}}}
indexer = {"name": NAME, "dataSourceName": "hvac-data", "targetIndexName": NAME, "skillsetName": NAME,
           "schedule": {"interval": "PT1H"}, "parameters": {"configuration": {
               "indexedFileNameExtensions": ".pdf", "allowSkillsetToReadFileData": True}}}

if __name__ == "__main__":
    for kind, definition in [("indexes", index), ("skillsets", skillset), ("indexers", indexer)]:
        response = requests.put(f"{os.environ['AZURE_SEARCH_ENDPOINT'].rstrip('/')}/{kind}/{NAME}",
                                params={"api-version": "2025-09-01"}, json=definition, timeout=60,
                                headers={"api-key": os.environ["AZURE_SEARCH_API_KEY"]})
        if not response.ok:
            raise RuntimeError(f"{kind}: {response.status_code}: {response.text}")
        print(kind, response.status_code)
