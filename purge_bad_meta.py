from semantic_engine import NativeERPSemanticEngine

def purge_incorrect_metadata():
    print("=================================================================")
    print("🧹 PURGING ACCIDENTAL METADATA ENTRY FROM VECTOR RING")
    print("=================================================================")
    
    # Initialize the semantic engine to gain access to the collection pointers
    engine = NativeERPSemanticEngine()
    
    # Using the exact structural ID string showing in the audit logs
    target_bad_id = "doc_udf_meta_ORTT_UserSign"

    
    print(f"[*] Targeting document ID for deletion: {target_bad_id}")
    
    try:
        # Delete only the specific row from the documentation collection
        engine.doc_collection.delete(ids=[target_bad_id])
        print("[⚡ SUCCESS] Bad metadata entry completely expunged from ChromaDB.")
    except Exception as e:
        print(f"[🚨 ERROR] Failed to delete entry: {str(e)}")

if __name__ == "__main__":
    purge_incorrect_metadata()

