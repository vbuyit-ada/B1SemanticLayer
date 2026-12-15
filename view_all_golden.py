import json
from semantic_engine import NativeERPSemanticEngine

def audit_vector_golden_ring():
    print("=================================================================")
    print("🔍 CHROMADB AUDIT TOOL: INSPECTING GOLDEN QUERIES RING")
    print("=================================================================")
    
    engine = NativeERPSemanticEngine()
    
    print("[*] Retrieving all records from 'sap_b1_golden_queries'...")
    try:
        # 讀取 golden_collection
        all_records = engine.golden_collection.get()
        
        ids = all_records.get('ids', [])
        documents = all_records.get('documents', []) # 這裡存的是自然語言問題
        metadatas = all_records.get('metadatas', []) # 這裡存的是正確的 T-SQL
        
        total_records = len(ids)
        print(f"[⚡ STATUS] Found exactly {total_records} golden queries.\n")
        print("-----------------------------------------------------------------")
        
        if total_records == 0:
            print("[!] The golden queries collection is completely empty.")
            return
            
        for idx in range(total_records):
            print(f"📄 GOLDEN QUERY {idx + 1} OF {total_records}")
            print(f" -> Unique ID: {ids[idx]}")
            print(f" -> User Question: {documents[idx]}")
            if metadatas and metadatas[idx]:
                print(f" -> Target T-SQL:\n{metadatas[idx].get('sql')}")
            print("-----------------------------------------------------------------")
            
    except Exception as err:
        print(f"[🚨 ABORT] Failed to read from golden collection: {str(err)}")

if __name__ == "__main__":
    audit_vector_golden_ring()
