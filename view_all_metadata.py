import json
from semantic_engine import NativeERPSemanticEngine

def audit_vector_documentation_ring():
    print("=================================================================")
    print("🔍 CHROMADB AUDIT TOOL: INSPECTING ALL DOCUMENTATION LAYER METADATA")
    print("=================================================================")
    
    # 1. Initialize the semantic engine to mount your persistent storage client
    engine = NativeERPSemanticEngine()
    
    print("[*] Retrieving all records from 'sap_b1_documentation'...")
    try:
        # Calling .get() with no specific IDs returns all stored items in the collection
        all_records = engine.doc_collection.get()
        
        ids = all_records.get('ids', [])
        documents = all_records.get('documents', [])
        metadatas = all_records.get('metadatas', [])
        
        total_records = len(ids)
        print(f"[⚡ STATUS] Found exactly {total_records} trained metadata documents.\n")
        print("-----------------------------------------------------------------")
        
        if total_records == 0:
            print("[!] The documentation collection is completely empty.")
            return
            
        # 2. Iterate and print each rule clearly for visual verification
        for idx in range(total_records):
            print(f"📄 RECORD {idx + 1} OF {total_records}")
            print(f" -> Unique ID:   {ids[idx]}")
            if metadatas and metadatas[idx]:
                print(f" -> Metadata:    {json.dumps(metadatas[idx])}")
            print(f" -> Stored Rule Text:\n{documents[idx]}")
            print("-----------------------------------------------------------------")
            
    except Exception as err:
        print(f"[🚨 ABORT] Failed to read from vector client collection: {str(err)}")

if __name__ == "__main__":
    audit_vector_documentation_ring();
