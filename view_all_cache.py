import chromadb

print("=================================================================")
print("🔍 CHROMADB AUDIT TOOL: INSPECTING DYNAMIC QUERY CACHE RING")
print("=================================================================")

# Initialize client pointing to your local storage path
client = chromadb.PersistentClient(path="./.chromadb_storage")

try:
    # Target the execution ring bound to engine.cache_collection
    collection = client.get_collection(name="sap_b1_query_cache")
    results = collection.get()
    count = len(results['ids'])
    
    print(f"[*] Retrieving all records from 'sap_b1_query_cache'...")
    print(f"[⚡ STATUS] Found exactly {count} dynamic dynamic cache injections.\n")
    
    for i in range(count):
        print("-" * 65)
        print(f"📄 ACTIVE CACHE ENTRY {i + 1} OF {count}")
        print(f" -> Unique ID: {results['ids'][i]}")
        print(f" -> User Question: {results['documents'][i]}")
        print(f" -> Cached T-SQL:")
        print(f"{results['metadatas'][i].get('sql')}")
    print("-" * 65)

except Exception as e:
    print(f"[🚨 CRITICAL] Could not access cache collection ring: {e}")
