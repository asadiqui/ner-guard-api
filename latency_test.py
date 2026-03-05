import urllib.request
import urllib.error
import time
import json
import random

# Moroccan Context Data Generators
FR_TEMPLATES = [
    "Le client {name} a signé le contrat le 12 mai. Son numéro de téléphone est le {phone} et son CIN est le {cin}.",
    "Veuillez contacter {name} au {phone} concernant son passeport numéro {cin}.",
    "Monsieur {name}, porteur de la carte d'identité {cin}, a transféré la somme à {other_name}.",
    "{name} a accepté les termes du prêt immobilier. Contact: {phone}.",
    "Le dossier de {name} (CIN: {cin}) a été validé par notre bureau situé à Casablanca."
]

AR_TEMPLATES = [
    "قام {name} بتوقيع العقد. يمكن التواصل معه على الرقم {phone} أو من خلال رقم البطاقة الوطنية {cin}.",
    "المرجو الاتصال بـ {name} على الرقم {phone} بخصوص جواز السفر الخاص به.",
    "السيد {name}، الحامل للبطاقة الوطنية رقم {cin}، قام بتحويل المبلغ إلى {other_name}.",
    "وافق {name} على الشروط المرجعية للقرض. رقم الهاتف: {phone}.",
    "تمت مراجعة ملف {name} (رقم البطاقة: {cin}) بنجاح في فرع الرباط."
]

NAMES = [
    "Anas Arbaoui", "Youssef Mensoum", "Karim Benali", "Fatima Zahra", 
    "Mehdi El Fassi", "Amina Alaoui", "Omar Radi", "Sara Mansour", 
    "Khadija Idrissi", "Rachid Tazi"
]
CINS = ["AB123456", "CD789012", "BK554433", "EE112233", "AE998877", "BE445566", "MA112233", "G123456"]
PHONES = ["0601020304", "0666112233", "+212600112233", "0655443322", "0677889900", "+212661234567"]

def generate_prompts(count=100):
    """Generates a list of simulated user prompts alternating between French and Arabic."""
    prompts = []
    for i in range(count):
        name = random.choice(NAMES)
        other_name = random.choice([n for n in NAMES if n != name])
        cin = random.choice(CINS)
        phone = random.choice(PHONES)
        
        # Alternate between French and Arabic
        if i % 2 == 0:
            template = random.choice(FR_TEMPLATES)
        else:
            template = random.choice(AR_TEMPLATES)
            
        prompts.append(template.format(name=name, other_name=other_name, cin=cin, phone=phone))
    return prompts

def run_benchmark():
    url = "http://127.0.0.1:8000/sanitize"
    prompts = generate_prompts(100)
    
    latencies = []
    log_data = []
    
    print(f"Starting CPU Latency Benchmark with {len(prompts)} requests...")
    
    for idx, prompt in enumerate(prompts):
        payload = {"prompt": prompt}
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
        
        start_time = time.time()
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
                end_time = time.time()
                
                latency_ms = (end_time - start_time) * 1000
                latencies.append(latency_ms)
                
                log_data.append({
                    "request_id": idx + 1,
                    "latency_ms": round(latency_ms, 2),
                    "original_prompt": prompt,
                    "response": result
                })
                
                # Print progress every 10 requests
                if (idx + 1) % 10 == 0:
                    print(f"Processed {idx + 1}/100 requests...")
                    
        except urllib.error.URLError as e:
            print(f"Request {idx+1} failed: {e}")
            break
            
    if latencies:
        avg_latency = sum(latencies) / len(latencies)
        print("\n--- Benchmark Completed ---")
        print(f"Total Requests: {len(latencies)}")
        print(f"Average CPU Latency: {avg_latency:.2f} ms")
        print(f"Min Latency: {min(latencies):.2f} ms")
        print(f"Max Latency: {max(latencies):.2f} ms")
        
        # Save detailed logs
        log_filename = "latency_test_log.json"
        with open(log_filename, "w", encoding="utf-8") as f:
            json.dump({
                "summary": {
                    "total_requests": len(latencies),
                    "average_latency_ms": round(avg_latency, 2),
                    "min_latency_ms": round(min(latencies), 2),
                    "max_latency_ms": round(max(latencies), 2)
                },
                "details": log_data
            }, f, ensure_ascii=False, indent=2)
            
        print(f"\nDetailed request/response mappings saved to {log_filename}")
    else:
        print("No successful requests completed. Check if the server is running.")

if __name__ == "__main__":
    run_benchmark()
