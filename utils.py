import re
import pandas as pd
from typing import List, Dict, Tuple

# Danh sách các từ khóa chỉ DƯỢC LIỆU thật (nguồn gốc tự nhiên)
# Đây là các indicator mạnh cho thấy đó là dược liệu
DUOC_LIEU_INDICATORS = [
    # Bộ phận thực vật
    'lá', 'rễ', 'củ', 'thân', 'vỏ', 'hoa', 'quả', 'hạt', 'cành', 
    'nhựa', 'tinh dầu', 'gỗ', 'thân rễ', 'vỏ thân', 'vỏ rễ', 'vỏ cành',
    'vỏ quả', 'hạt giống', 'mầm', 'búp', 'nụ', 'cánh hoa', 'đài hoa',
    'núm nhụy', 'nhị', 'phấn hoa', 'mủ', 'phần trên mặt đất', 'toàn cây',
    # Bộ phận động vật
    'xương', 'mai', 'da', 'yếm', 'sừng', 'máu', 'thịt', 'mật', 'gan',
    'ruột', 'bào thai', 'dạ dày', 'nọc', 'cầu', 'thận',
]

# Các suffixes/patterns chỉ hoạt chất hóa dược (KHÔNG PHẢI dược liệu)
HOAT_CHAT_PATTERNS = [
    # Muối hóa dược
    r'hydroclorid$', r'hydrochloride$', r'sulfat$', r'sulfate$', 
    r'acetat$', r'acetate$', r'citrat$', r'citrate$', r'tartrat$', r'tartrate$',
    r'phosphat$', r'phosphate$', r'nitrat$', r'nitrate$', r'oxalat$', r'oxalate$',
    r'maleat$', r'maleate$', r'fumarat$', r'fumarate$', r'succinat$', r'succinate$',
    r'lactat$', r'lactate$', r'benzoat$', r'benzoate$', r'clorid$', r'chloride$',
    r'bromid$', r'bromide$', r'iodid$', r'iodide$', r'natri$', r'kali$',
    r'calci$', r'magnesi$', r'nhôm$', r'kẽm$', r'sắt$',
    
    # Tên hoạt chất đặc trưng
    r'^Acid\s', r'^Acet(?!iso)', r'^Ace[a-z]+ol', r'^Aciclo', r'^Adren',
    r'^Albumin', r'^Alcol', r'^Amin', r'^Amox', r'^Ampho', r'^Ampi',
    r'^Aten', r'^Ator', r'^Azith', r'^Benz', r'^Bismu',
    r'^Bromh', r'^Buspi', r'^Calc[^i]', r'^Captop', r'^Carba', r'^Cefa',
    r'^Cefi', r'^Ceftri', r'^Chlor', r'^Cipro', r'^Clarit', r'^Clind',
    r'^Clobet', r'^Clotri', r'^Codein', r'^Colchi', r'^Dexam', r'^Diaz',
    r'^Diclo', r'^Digox', r'^Dilti', r'^Doxycyc', r'^Enalapri', r'^Erythro',
    r'^Etham', r'^Famoti', r'^Flucon', r'^Fluoxi', r'^Flurbi', r'^Furo',
    r'^Genta', r'^Glibenc', r'^Glicla', r'^Gluco', r'^Glycerol', r'^Granis',
    r'^Halope', r'^Hepa', r'^Hydral', r'^Hydro', r'^Ibupr', r'^Indome',
    r'^Insulin', r'^Iprat', r'^Isosor', r'^Iverm', r'^Keto', r'^Lactu', 
    r'^Lamo', r'^Lansop', r'^Levofl', r'^Lidoc', r'^Lisin', r'^Loper',
    r'^Lora', r'^Losart', r'^Magne', r'^Meben', r'^Meflo', r'^Melox',
    r'^Metfor', r'^Methyl', r'^Metro', r'^Micon', r'^Midaz', r'^Morph',
    r'^Naprox', r'^Neost', r'^Nifed', r'^Nitro', r'^Norfl', r'^Nystat',
    r'^Oflox', r'^Omepra', r'^Ondans', r'^Oxyt', r'^Parace', r'^Parox',
    r'^Penic', r'^Pento', r'^Pheno', r'^Pirac', r'^Praxi', r'^Predni',
    r'^Prilo', r'^Procai', r'^Proge', r'^Prome', r'^Propa', r'^Propra',
    r'^Pyrid', r'^Quini', r'^Ranit', r'^Rifam', r'^Rispo', r'^Salbu',
    r'^Sertr', r'^Silden', r'^Simva', r'^Sodium', r'^Spiro', r'^Strep',
    r'^Sulfa', r'^Tamox', r'^Tetra', r'^Theop', r'^Tiamo', r'^Tobra',
    r'^Trama', r'^Trimet', r'^Valpr', r'^Vancom', r'^Verapam', r'^Vitamin',
    r'^Warfar', r'^Zidov',
    
    # Các tiền tố đặc biệt chỉ hóa dược
    r'^All-', r'^Alpha-', r'^Beta-', r'^Gamma-', r'^Delta-',
    r'^Cis-', r'^Trans-', r'^D-', r'^L-', r'^DL-', r'^N-', r'^O-',
    r'^Poly-', r'^Mono-', r'^Di-', r'^Tri-', r'^Tetra-', r'^Penta-',
    
    # Pattern số đầu dòng
    r'^\d+', r'^[0-9]+\.',
    
    # Các tên thuốc phổ biến khác
    r'^Thiamine', r'^Riboflavin', r'^Folic', r'^Cyanocobalamin',
    r'^Retinol', r'^Cholecalciferol', r'^Tocopherol', r'^Phytomenadion',
    r'^Ergocalciferol', r'^Calcitriol', r'^Alfacalcidol',
    r'^Biotin', r'^Pantothenic', r'^Pyridoxine', r'^Niacin',
    
    # Suffix phổ biến của hoạt chất
    r'azol$', r'pril$', r'sartan$', r'olol$', r'dipine$', r'statin$',
    r'mycin$', r'cillin$', r'cycline$', r'floxacin$', r'xone$',
    r'pinaverium$', r'prazole$', r'tidine$', r'diphenylhydramin$',
]

# Danh sách hoạt chất/thuốc CỤ THỂ thường bị nhầm
BLACKLIST_EXACT = {
    'abacavir', 'acebutolol', 'acenocoumarol', 'acetazolamid', 'acetylcystein',
    'aciclovir', 'adrenalin', 'adenosin', 'allopurinol', 'alprazolam',
    'amikacin', 'amlodipin', 'amiodaron', 'amitriptylin', 'amoxicilin',
    'ampicilin', 'artemether', 'artesunate', 'aspirin', 'atenolol',
    'atorvastatin', 'azithromycin', 'baclofen', 'betamethason', 'bisoprolol',
    'bromhexin', 'budesonid', 'bupivacain', 'buprenorphin', 'busulfan',
    'caffein', 'candesartan', 'captopril', 'carbamazepin', 'carvedilol',
    'cefaclor', 'cefadroxil', 'cefalexin', 'cefazolin', 'cefdinir',
    'cefepim', 'cefixim', 'cefotaxim', 'cefpodoxim', 'ceftazidim',
    'ceftriaxon', 'cefuroxim', 'celecoxib', 'cetirizin', 'chloramphenicol',
    'chlorpheniramin', 'ciprofloxacin', 'cisplatin', 'clarithromycin',
    'clindamycin', 'clobetasol', 'clonazepam', 'clopidogrel', 'clotrimazol',
    'clozapin', 'codein', 'colchicin', 'cotrimoxazol', 'cyclophosphamid',
    'dapson', 'dexamethason', 'dextromethorphan', 'diazepam', 'diclofenac',
    'digoxin', 'diltiazem', 'diphenhydramin', 'domperidon', 'donepezil',
    'dopamin', 'doxorubicin', 'doxycyclin', 'droperidol', 'duloxetin',
    'efavirenz', 'enalapril', 'enoxaparin', 'ephedrin', 'epinephrin',
    'ergotamin', 'erythromycin', 'escitalopram', 'esomeprazol', 'ethambutol',
    'ethinylestradiol', 'ethosuximid', 'etoposid', 'famotidin', 'felodipine',
    'fentanyl', 'fexofenadin', 'fluconazol', 'fluocinolon', 'fluorouracil',
    'fluoxetin', 'fluphenazin', 'flurbiprofen', 'folic acid', 'formoterol',
    'furosemid', 'gabapentin', 'ganciclovir', 'gemcitabin', 'gentamicin',
    'glibenclamid', 'gliclazid', 'glimepirid', 'glipizid', 'glucosamin',
    'glyceryl trinitrat', 'granisetron', 'griseofulvin',
    'haloperidol', 'halothan', 'heparin', 'hydralazin', 'hydrochlorothiazid',
    'hydrocortison', 'hydroxychloroquin', 'hydroxyzin', 'hyoscin',
    'ibuprofen', 'imatinib', 'imipenem', 'imipramin', 'indapamid',
    'indomethacin', 'ipratropium', 'irbesartan', 'isofluran', 'isoniazid',
    'isosorbid', 'itraconazol', 'ivermectin',
    'kanamycin', 'ketamin', 'ketoconazol', 'ketoprofen', 'ketorolac',
    'labetalol', 'lactulose', 'lamivudin', 'lamotrigin', 'lansoprazol',
    'latanoprost', 'leflunomid', 'letrozol', 'levetiracetam', 'levofloxacin',
    'levonorgestrel', 'levothyroxin', 'lidocain', 'linezolid', 'lisinopril',
    'lithium', 'loperamid', 'loratadin', 'lorazepam', 'losartan',
    'mebendazol', 'meclozin', 'medroxyprogesterone', 'mefenamic acid',
    'mefloquin', 'meloxicam', 'mercaptopurin', 'meropenem', 'mesalazin',
    'metformin', 'methadone', 'methimazol', 'methotrexat', 'methyldopa',
    'methylprednisolon', 'metoclopramid', 'metolazon', 'metoprolol',
    'metronidazol', 'miconazol', 'midazolam', 'mifepristone', 'milrinone',
    'minocyclin', 'minoxidil', 'mirtazapin', 'misoprostol', 'mometason',
    'montelukast', 'morphin', 'moxifloxacin', 'mupirocin',
    'nabumetone', 'nadolol', 'naloxon', 'naltrexon', 'naproxen',
    'neomycin', 'neostigmin', 'nevirapine', 'niclosamid', 'nicotinamid',
    'nifedipin', 'nitrazepam', 'nitrofurantoin', 'nitroglycerin', 'nitroprusside',
    'noradrenalin', 'norepinephrin', 'norethisterone', 'norfloxacin',
    'nortriptylin', 'nystatin',
    'ofloxacin', 'olanzapin', 'olmesartan', 'omeprazol', 'ondansetron',
    'orlistat', 'oseltamivir', 'oxacillin', 'oxaliplatin', 'oxazepam',
    'oxcarbazepine', 'oxybutynin', 'oxycodon', 'oxytocin',
    'paclitaxel', 'pantoprazol', 'paracetamol', 'paroxetin', 'penicillin',
    'pentazocin', 'pentoxifyllin', 'perindopril', 'permethrin', 'pethidin',
    'phenobarbital', 'phenoxymethylpenicillin', 'phenylephrin', 'phenytoin',
    'pilocarpin', 'piperacillin', 'piracetam', 'piritramid', 'piroxicam',
    'posaconazol', 'pralidoxim', 'pramipexol', 'pravastatin', 'praziquantel',
    'prazosin', 'prednisolon', 'prednison', 'pregabalin', 'prilocain',
    'primaquin', 'probenecid', 'procainamid', 'procain', 'prochlorperazin',
    'progesterone', 'promazin', 'promethazin', 'propafenon', 'propofol',
    'propranolol', 'propylthiouracil', 'protamin', 'pyrazinamid', 'pyridostigmin',
    'pyridoxin', 'pyrimethamine',
    'quetiapin', 'quinapril', 'quinidin', 'quinin',
    'rabeprazol', 'raloxifen', 'ramipril', 'ranitidin', 'remifentanil',
    'rifabutin', 'rifampicin', 'rifaximin', 'risperidon', 'ritonavir',
    'rituximab', 'rivaroxaban', 'rivastigmin', 'rizatriptan', 'rocuronium',
    'ropivacain', 'rosuvastatin',
    'salbutamol', 'salmeterol', 'saquinavir', 'selegilin', 'sertralin',
    'sevofluran', 'sildenafil', 'simvastatin', 'sirolimus', 'sodium', 'sotalol',
    'spironolacton', 'stavudin', 'streptomycin', 'streptokinase', 'sucralfat',
    'sufentanil', 'sulfadiazin', 'sulfamethoxazol', 'sulfasalazin', 'sulpirid',
    'sumatriptan', 'sunitinib',
    'tacrolimus', 'tamoxifen', 'tamsulosin', 'telmisartan', 'temazepam',
    'tenofovir', 'terazosin', 'terbinafin', 'terbutalin', 'testosterone',
    'tetracyclin', 'theophyllin', 'thiamin', 'thiopental', 'tiamulina',
    'ticagrelor', 'timolol', 'tinidazol', 'tioconazol', 'tiotropium',
    'tipranavir', 'tobramycin', 'tolbutamid', 'tolterodine', 'topiramat',
    'tramadol', 'trandolapril', 'tranexamic acid', 'trastuzumab', 'trazodone',
    'triamcinolon', 'triamteren', 'trifluoperazin', 'trihexyphenidyl',
    'trimethoprim', 'tropicamid', 'trospium',
    'ursodeoxycholic acid',
    'valacyclovir', 'valganciclovir', 'valproic acid', 'valsartan', 'vancomycin',
    'vardenafil', 'vecuronium', 'venlafaxin', 'verapamil', 'vigabatrin',
    'vincristin', 'vinblastin', 'voriconazol',
    'warfarin',
    'zidovudin', 'ziprasidon', 'zoledronic acid', 'zolpidem', 'zonisamid',
    'zopiclone',
}

def normalize_name(text: str) -> str:
    """Chuẩn hóa tên để so sánh"""
    text = text.lower().strip()
    # Loại bỏ số thứ tự đầu dòng
    text = re.sub(r'^\d+[\.,\s]+', '', text)
    # Loại bỏ các ký tự đặc biệt
    text = re.sub(r'[,\.\(\)\[\]]', '', text)
    return text.strip()

def is_duoc_lieu_advanced(ten: str, bo_phan: str) -> Tuple[bool, str]:
    """
    Phân loại chính xác có phải là DƯỢC LIỆU hay không.
    
    DƯỢC LIỆU là nguyên liệu có nguồn gốc TỰ NHIÊN (thực vật, động vật, khoáng vật)
    dùng làm thuốc. Đặc điểm nhận dạng:
    1. Có bộ phận dùng (lá, rễ, củ, thân, vỏ, hoa, quả...)
    2. Tên thường là tên tiếng Việt hoặc tên Latinh của thực vật/động vật
    3. KHÔNG phải là hoạt chất đơn lẻ, muối hóa dược, hay thuốc tổng hợp
    
    Returns:
        Tuple[bool, str]: (is_duoc_lieu, reason)
    """
    ten_clean = ten.strip()
    ten_normalized = normalize_name(ten)
    bo_phan_clean = bo_phan.strip().lower() if bo_phan else ''
    
    # 1. Nếu tên rỗng -> LOẠI
    if not ten_clean or len(ten_clean) < 2:
        return False, "Tên quá ngắn hoặc rỗng"
    
    # 2. Nếu CÓ BỘ PHẬN DÙNG rõ ràng -> ĐÂY LÀ DƯỢC LIỆU
    if bo_phan_clean:
        for indicator in DUOC_LIEU_INDICATORS:
            if indicator in bo_phan_clean:
                return True, f"Có bộ phận dùng: {bo_phan_clean}"
    
    # 3. Kiểm tra blacklist hoạt chất (tên chuẩn hóa)
    for blacklisted in BLACKLIST_EXACT:
        if blacklisted in ten_normalized or ten_normalized in blacklisted:
            return False, f"Hoạt chất/thuốc: {blacklisted}"
    
    # 4. Kiểm tra các pattern hoạt chất hóa dược
    for pattern in HOAT_CHAT_PATTERNS:
        if re.search(pattern, ten_clean, re.IGNORECASE):
            return False, f"Pattern hoạt chất: {pattern}"
    
    # 5. Nếu bắt đầu bằng chữ thường -> không phải dược liệu (thường là hoạt chất)
    if ten_clean[0].islower():
        return False, "Tên bắt đầu bằng chữ thường"
    
    # 6. Nếu chứa các từ Latinh/y dược đặc trưng -> khả năng là hoạt chất
    chemical_indicators = [
        ' acid', '-acid', 'sodium', 'potassium', 'calcium', 'magnesium',
        'hydrochloride', 'sulfate', 'chloride', 'bromide', 'iodide',
    ]
    for indicator in chemical_indicators:
        if indicator in ten_clean.lower():
            return False, f"Chứa từ hóa dược: {indicator}"
    
    # 7. Còn lại: KHÔNG CHẮC CHẮN -> cần review thủ công
    # Mặc định: nếu không có bộ phận dùng và không match pattern nào 
    # -> có thể là dược liệu hoặc hoạt chất, cần kiểm tra
    if not bo_phan_clean:
        return False, "Không có bộ phận dùng - cần kiểm tra"
    
    return True, "Tên hợp lệ với bộ phận dùng"


def parse_line(line: str) -> Dict:
    """Parse một dòng từ OCR thành dict có cấu trúc"""
    line = line.strip()
    if not line:
        return None
    
    result = {
        'ten': '',
        'bo_phan': '',
        'trang': '',
        'thong_tin_khac': ''
    }
    
    # Pattern: Tên (bộ phận), thông tin, số trang
    pattern_with_parentheses = r'^(.+?)\s*\(([^)]+)\)\s*,?\s*(.*)$'
    match = re.match(pattern_with_parentheses, line)
    
    if match:
        ten_part = match.group(1).strip()
        bo_phan = match.group(2).strip()
        remaining = match.group(3).strip()
        
        result['ten'] = ten_part
        result['bo_phan'] = bo_phan
        
        # Tìm số trang
        page_match = re.search(r'(\d+|P-\d+|P\.\d+|P\d+)$', remaining)
        if page_match:
            result['trang'] = page_match.group(1)
            before_page = remaining[:page_match.start()].strip()
            if before_page:
                result['thong_tin_khac'] = before_page.rstrip(',').strip()
        else:
            result['thong_tin_khac'] = remaining
    else:
        # Pattern: Tên , thông tin , số trang
        page_match = re.search(r'(\d+|P-\d+|P\.\d+|P\d+)$', line)
        if page_match:
            ten_part = line[:page_match.start()].strip()
            result['trang'] = page_match.group(1)
            
            # Tìm dấu phẩy cuối để tách thông tin khác
            comma_pos = ten_part.rfind(',')
            if comma_pos > 0:
                result['ten'] = ten_part[:comma_pos].strip()
                result['thong_tin_khac'] = ten_part[comma_pos+1:].strip()
            else:
                result['ten'] = ten_part
        else:
            result['ten'] = line
    
    # Clean up tên
    result['ten'] = result['ten'].rstrip(',').strip()
    
    return result


def process_extracted_text(text: str) -> List[Dict]:
    """
    Xử lý text trích xuất từ OCR.
    Trả về danh sách các mục (chưa phân loại dược liệu/hoạt chất).
    """
    lines = text.split('\n')
    results = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        parsed = parse_line(line)
        if parsed and parsed['ten']:
            results.append(parsed)
    
    return results


def create_dataframe(data: List[Dict]) -> pd.DataFrame:
    """Tạo DataFrame từ danh sách dữ liệu"""
    df = pd.DataFrame(data)
    if df.empty:
        df = pd.DataFrame(columns=['Tên dược liệu', 'Bộ phận', 'Trang', 'Thông tin khác'])
    else:
        df.columns = ['Tên dược liệu', 'Bộ phận', 'Trang', 'Thông tin khác']
        df = df.replace('', '-')
    
    return df


def validate_and_classify_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict]:
    """
    Phân loại và validate dữ liệu.
    
    Returns:
        Tuple[duoc_lieu_df, loai_bo_df, stats]: 
            - duoc_lieu_df: DataFrame chỉ chứa DƯỢC LIỆU
            - loai_bo_df: DataFrame chứa các mục bị loại bỏ (hoạt chất/thuốc)
            - stats: Thống kê
    """
    duoc_lieu_items = []
    loai_bo_items = []
    can_review = []
    
    for idx, row in df.iterrows():
        ten = row['Tên dược liệu']
        bo_phan = row['Bộ phận']
        
        is_dl, reason = is_duoc_lieu_advanced(ten, bo_phan)
        
        if is_dl:
            duoc_lieu_items.append(row.to_dict())
        else:
            item_info = row.to_dict()
            item_info['Lý do loại'] = reason
            loai_bo_items.append(item_info)
            
            # Nếu lý do là "cần kiểm tra" -> thêm vào review
            if 'kiểm tra' in reason.lower():
                can_review.append(f"Dòng {idx+1}: {ten} - {reason}")
    
    duoc_lieu_df = pd.DataFrame(duoc_lieu_items) if duoc_lieu_items else pd.DataFrame(
        columns=['Tên dược liệu', 'Bộ phận', 'Trang', 'Thông tin khác']
    )
    
    loai_bo_df = pd.DataFrame(loai_bo_items) if loai_bo_items else pd.DataFrame(
        columns=['Tên dược liệu', 'Bộ phận', 'Trang', 'Thông tin khác', 'Lý do loại']
    )
    
    stats = {
        'total': len(df),
        'duoc_lieu': len(duoc_lieu_items),
        'loai_bo': len(loai_bo_items),
        'co_trang': len(duoc_lieu_df[duoc_lieu_df['Trang'] != '-']) if len(duoc_lieu_df) > 0 else 0,
        'co_bo_phan': len(duoc_lieu_df[duoc_lieu_df['Bộ phận'] != '-']) if len(duoc_lieu_df) > 0 else 0,
        'can_review': can_review,
    }
    
    return duoc_lieu_df, loai_bo_df, stats


def validate_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    """
    Wrapper function cho validate cơ bản (tương thích ngược với code cũ).
    Trả về DataFrame đã lọc và stats.
    """
    duoc_lieu_df, loai_bo_df, stats = validate_and_classify_data(df)
    return duoc_lieu_df, stats
