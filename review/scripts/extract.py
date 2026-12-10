"""Abstract-level data extraction for the 2025-2026 included studies."""
import json, re, sys

d = json.load(open(sys.argv[1]))
recs = [(i, r) for i, r in enumerate(d) if r['screen'] == 'include' and r['year'] in (2025, 2026)]

DATASETS = {
    'CICIoT2023': r'CIC[- _]?IoT[- _]?2023',
    'TON_IoT': r'To?N[- _]?IoT',
    'Bot-IoT': r'Bo?T[- _]?IoT(?![- _]?2)',
    'N-BaIoT': r'N[- _]?BaIoT',
    'Edge-IIoTset': r'Edge[- _]?IIoT',
    'X-IIoTID': r'X[- _]?IIoTID',
    'NSL-KDD': r'NSL[- _]?KDD',
    'KDD Cup 99': r'KDD[- _]?(Cup)?[- _]?99',
    'UNSW-NB15': r'UNSW[- _]?NB[- _]?15',
    'CIC-IDS2017': r'CIC[- _]?IDS[- _]?2017',
    'CSE-CIC-IDS2018': r'(CSE[- _]?)?CIC[- _]?IDS[- _]?2018',
    'CIC-DDoS2019': r'CIC[- _]?DDoS[- _]?2019|CIC[- _]?IDS[- _]?2019',
    'IoT-23': r'IoT[- _]?23\b',
    'MQTT-IoT-IDS2020': r'MQTT[- _]?IoT[- _]?IDS',
    'WUSTL-IIoT': r'WUSTL',
    'RT-IoT2022': r'RT[- _]?IoT[- _]?2022',
    'IoTID20': r'IoT[- _]?ID[- _]?20',
    '5G-NIDD': r'5G[- _]?NIDD',
    'CIC-IoMT2024': r'CIC[- _]?IoMT',
    'CICIoV2024': r'CIC[- _]?IoV',
    'Car-Hacking': r'Car[- _]?Hacking',
    'WSN-DS': r'WSN[- _]?DS',
    'TII-SSRC-23': r'TII[- _]?SSRC',
    'MedBIoT': r'MedBIoT',
    'CICIDS (unspecified year)': r'CIC[- _]?IDS(?![- _]?20)',
    'SWaT/WADI': r'SWaT|WADI',
    'IDSIoT2024': r'IDS[- _]?IoT[- _]?2024',
    'CIC-BCCC-NRC': r'CIC[- _]?BCCC',
    'ACI-IoT-2023': r'ACI[- _]?IoT',
    'CIC-IIoT2025': r'CIC[- _]?IIoT',
}
MODELS = {
    'CNN': r'\bCNN|convolutional', 'LSTM': r'LSTM|long short[- ]term', 'GRU': r'\bGRU',
    'Transformer/attention': r'transformer|attention', 'Autoencoder': r'auto[- ]?encoder|\bVAE\b',
    'DNN/MLP': r'\bDNN\b|\bMLP\b|deep neural network|multi[- ]?layer perceptron|\bANN\b',
    'GNN': r'\bGNN|graph neural|\bGCN|\bGAT\b|graph attention|graph convolution',
    'GAN': r'\bGAN\b|generative adversarial', 'Random forest/trees': r'random forest|decision tree|XGBoost|LightGBM|gradient boost|\btree',
    'SVM': r'\bSVM|support vector', 'Isolation forest': r'isolation forest',
    'Reinforcement learning': r'reinforcement|\bDQN|Q-learning', 'LLM/foundation model': r'\bLLM|large language|foundation model',
    'Other ML (ELM, DBN, KAN, ...)': r'\bELM\b|extreme learning|\bDBN\b|deep belief|\bKAN\b|\bTCN\b',
}
LIGHT = {
    'Pruning': r'prun', 'Quantization': r'quantiz', 'Knowledge distillation': r'distill',
    'TinyML': r'tinyml|tiny ml', 'Feature selection/reduction': r'feature selection|feature reduction|\bPCA\b|principal component',
    'Sparsification/compression': r'sparsif|compress', 'Lightweight design (stated)': r'lightweight|light-weight|resource[- ]efficient|low[- ]complexity',
}
AGG = {
    'FedAvg': r'FedAvg|federated averaging', 'FedProx': r'FedProx', 'SCAFFOLD': r'SCAFFOLD', 'FedNova': r'FedNova',
    'Adaptive (FedAdam/Yogi/AvgM)': r'FedAdam|FedYogi|FedAvgM|FedAdagrad',
    'Robust (Krum/median/trimmed/FLTrust)': r'Krum|median|trimmed|FLTrust|byzantine',
    'Personalized FL': r'personali[sz]', 'Clustered FL': r'cluster(ed|ing)[- ](federated|FL|based aggregation)|clustered', 'Hierarchical FL': r'hierarch',
    'Asynchronous FL': r'asynchron', 'Custom/weighted aggregation': r'weighted aggregation|novel aggregation|adaptive aggregation|aggregation (strategy|scheme|method|mechanism|algorithm)',
}
PRIV = {'Differential privacy': r'differential(ly)? priva|\bDP\b', 'Homomorphic encryption': r'homomorphic',
        'Secure aggregation/MPC': r'secure aggregation|multi[- ]party', 'Blockchain': r'blockchain'}

def found(dic, s):
    return [k for k, p in dic.items() if re.search(p, s, re.I)]

def yes(p, s):
    return 'Yes' if re.search(p, s, re.I) else 'Not reported'

rows = []
for i, r in recs:
    a = r['title'] + '. ' + r['abstract']
    ds = found(DATASETS, a)
    if 'CICIDS (unspecified year)' in ds and any(x.startswith('CIC-IDS') or x.startswith('CSE') for x in ds):
        ds.remove('CICIDS (unspecified year)')
    if not ds:
        g = re.findall(r'\b([A-Z][A-Za-z0-9_]*(?:[- ][A-Za-z0-9_]+){0,2}[0-9]{2,4}[A-Za-z0-9_-]*|[A-Z][A-Za-z_-]*[A-Z][A-Za-z0-9_-]+)\s+(?:benchmark\s+)?data\s?sets?\b', a)
        g = [x for x in g if not re.match(r'(IoT|IIoT|The|This|Our|Real|Public|Benchmark|Several|Multiple|Three|Two|Four)$', x)]
        ds = [f'{x} (other)' for x in dict.fromkeys(g)]
    mo = found(MODELS, a)
    hw = [m.group(0) for m in re.finditer(r'Raspberry Pi[ \d]*|Jetson[\w ]{0,10}|ESP32|Arduino|STM32|Cortex[- ]M\d|microcontroller|NodeMCU|testbed|test[- ]bed|real[- ]world deployment|physical (device|hardware)|real (device|hardware|implementation)|edge hardware|embedded (device|board)', a, re.I)]
    clients = re.findall(r'(\d+)\s+(?:\w+\s){0,2}(?:clients|devices|nodes|participants|parties)', a, re.I)
    acc = re.findall(r'(\d{2}(?:\.\d+)?)\s?%', a)
    rows.append({
        'ID': f'R{i:03d}', 'Title': r['title'], 'Authors': r['authors'], 'Year': r['year'], 'Venue': r['venue'],
        'Venue type': r['venue_type'], 'Link': r['url'],
        'Datasets': ', '.join(ds) or 'Not named',
        'Models': ', '.join(mo) or 'Not named',
        'Lightweight techniques': ', '.join(found(LIGHT, a)) or 'None reported',
        'Aggregation / FL variant': ', '.join(found(AGG, a)) or 'Not reported',
        'Privacy / security add-ons': ', '.join(found(PRIV, a)) or 'None reported',
        'Non-IID addressed': yes(r'non[- ]?iid|heterogene|dirichlet|skew', a),
        'Clients (as stated)': ', '.join(sorted(set(clients), key=int)) if clients else 'Not reported',
        'Model size reported': yes(r'model size|\d+(\.\d+)?\s?(KB|kB|MB|kilobytes|megabytes)\b|\d+(\.\d+)?\s?[KM]? ?param|parameters? (count|reduc)|memory footprint|footprint', a),
        'Latency reported': yes(r'\d+(\.\d+)?\s?(ms|milliseconds?|µs|us|microseconds?)\b|inference (time|latency|speed)|latency|detection time|response time|real[- ]time', a),
        'Communication cost reported': yes(r'communication (cost|overhead|efficien|round|load|traffic)|bandwidth|uplink|transmission (cost|overhead)|bytes|communication[- ]efficient', a),
        'Energy reported': yes(r'energy|power consumption|\bmJ\b|battery', a),
        'Real hardware': ('Yes: ' + ', '.join(sorted(set(h.strip() for h in hw)))) if hw else 'Not reported',
        'Cross-dataset test': yes(r'cross[- ](dataset|domain|environment)|unseen (dataset|environment|network|domain)|multiple datasets?.{0,40}(generali|transfer)|domain (adaptation|shift)|generali[sz]\w+ (to|across) (new|unseen|different)', a),
        'Unseen / zero-day attacks': yes(r'zero[- ]day|unseen attack|unknown attack|novel attack', a),
        'Code available': yes(r'github|open[- ]source (code|implementation|framework)|code (is|are) (publicly )?available|publicly release', a),
        'Accuracy values in abstract (%)': ', '.join(acc[:4]),
        'Sufficient information': 'Yes' if ds else 'No',
        'Abstract': r['abstract'],
    })
json.dump(rows, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
import collections
print(len(rows), collections.Counter(x['Sufficient information'] for x in rows))
