import pandas as pd

# Function to assign subcategory
def get_subcategory(name, main_type):
    # FOOD SERVICE
    if main_type == "Food Service":
        if any(word in name for word in ["restaurant", "eatery", "carinderia", "grill", "bbq"]):
            return "Restaurant / Eatery / Carinderia"
        if any(word in name for word in ["catering"]):
            return "Catering Services"
        if any(word in name for word in ["bakery", "bakeshop", "cake", "pastry", "bread"]):
            return "Bakery / Bakeshop / Pastry"
        if any(word in name for word in ["snack", "beverage", "milk tea", "milktea", "coffee", "cafe"]):
            return "Snack / Beverage Shop (Milk tea, coffee, etc.)"
        if any(word in name for word in ["processing", "processed", "manufacturing"]):
            return "Food Processing"
        if any(word in name for word in ["seafood", "fish", "specialty food"]):
            return "Seafood / Specialty Food"
        return "Restaurant / Eatery / Carinderia"

    # HEALTHCARE
    if main_type in ["Healthcare", "Healthcare/Pharmacy"]:
        if "dental" in name:
            return "Dental Clinic"
        if any(word in name for word in ["pharmacy", "drugstore", "drug"]):
            return "Pharmacy / Drugstore"
        if "optical" in name:
            return "Optical Clinic"
        if any(word in name for word in ["diagnostic", "laboratory", "lab"]):
            return "Diagnostic / Laboratory"
        if any(word in name for word in ["veterinary", "vet"]):
            return "Veterinary Clinic"
        if any(word in name for word in ["clinic", "medical", "health"]):
            return "Medical Clinic"
        return "Medical Clinic"

    # RETAIL STORE
    if main_type == "Retail Store":
        if any(word in name for word in ["sari-sari", "sari sari", "sarisari"]):
            return "Sari-sari store"
        if any(word in name for word in ["convenience", "mini mart", "minimart"]):
            return "Convenience Store / Mini Mart"
        if any(word in name for word in ["7eleven", "7-11", "711"]):
            return "Convenience Store / Mini Mart"
        if any(word in name for word in ["auto", "motor", "parts"]):
            return "Auto Parts & Supplies"
        if any(word in name for word in ["beauty", "cosmetic", "skincare"]):
            return "Beauty & Cosmetics"
        if any(word in name for word in ["fish stall", "fish", "seafood", "meat", "butcher", "rice retailing", "banana"]):
            return "Meat / Food Retail"
        if any(word in name for word in ["party", "event supply"]):
            return "Party Supplies"
        if any(word in name for word in ["online", "ecommerce", "e-commerce"]):
            return "Online Retail Shop"
        if any(word in name for word in ["merchandise", "general store", "store", "shop", "mart"]):
            return "General Merchandise"
        return "General Merchandise"

    # SERVICE BUSINESS (includes legacy "Services" labels)
    if main_type in ["Services", "Service Business"]:
        if any(word in name for word in ["computer shop", "internet café", "internet cafe", "pisonet", "wifi teleservices"]):
            return "Leasing / Commercial Spaces"
        if any(word in name for word in [
            "water refilling", "refilling station", "water station", "watersource",
            "purified water", "drinking water", "water supply"
        ]):
            return "Water Refilling Station"
        if any(word in name for word in ["transport", "trucking", "delivery", "logistics", "hauling"]):
            return "Transport Services"
        if any(word in name for word in [
            "repair shop", "repair services", "repair", "maintenance",
            "black smith", "blacksmith", "vulcanizing"
        ]):
            return "Repair and Maintenance Services"
        if any(word in name for word in [
            "training", "review center", "academy", "tutorial", "learning center",
            "school", "colleges", "college", "foundation"
        ]):
            return "Training Center / Review Center"
        if any(word in name for word in [
            "engineering", "engineer", "architect", "survey", "surveying", "electrical",
            "welding", "automotive", "auto service",
            "motorcycle repair", "computer", "internet", "network", "printing", "bookkeeping",
            "tailoring", "laundry",
            "travel", "tours", "law office", "barber", "salon", "spa", "refilling station",
            "water station", "water supply", "car wash", "carwash", "manufacturing"
        ]):
            return "Engineering Services"
        if any(word in name for word in [
            "finance", "financial", "lending", "loan", "insurance", "bank", "pawnshop",
            "pera padala", "cooperative", "credit", "money", "collection services"
        ]):
            return "Financial Services"
        if any(word in name for word in ["consult", "business service", "advisory"]):
            return "Business / Consultancy Services"
        if any(word in name for word in [
            "leasing", "lessor", "commercial space", "space rental", "rental", "rentals",
            "property rental", "house rental", "room rental", "boarding house", "boarding",
            "lodging", "inn", "travellers inn", "tourist inn", "lodge", "resort", "cottages",
            "building", "commercial lot"
        ]):
            return "Leasing / Commercial Spaces"
        return "Business / Consultancy Services"

    # WHOLESALE / DISTRIBUTION
    if main_type in ["Wholesale", "Wholesale/Distribution"]:
        if any(word in name for word in ["hardware", "construction"]):
            return "Hardware & Construction Supplies"
        if any(word in name for word in ["agri", "agricultural", "farm supply"]):
            return "Agricultural Supplies"
        if any(word in name for word in ["marine", "fishing", "net"]):
            return "Marine / Fishing Supplies"
        if any(word in name for word in ["steel", "roof", "roofing"]):
            return "Steel / Roofing Materials"
        if any(word in name for word in ["junk", "recycling", "scrap"]):
            return "Junk Shop / Recycling"
        if any(word in name for word in ["trading", "distributor", "distribution"]):
            return "General Trading"
        return "General Trading"

    # OTHER fallback
    return "Other"

def generate_subcategories(input_file="data_cleaned_categorized.xlsx", output_file="data_with_subcategories.xlsx"):
    source_df = pd.read_excel(input_file)
    source_df['Business_Name'] = source_df['Business_Name'].astype(str).str.lower()
    source_df['Business_Type'] = source_df['Business_Type'].astype(str).str.strip()
    source_df['Business_Subcategory'] = source_df.apply(
        lambda row: get_subcategory(row['Business_Name'], row['Business_Type']),
        axis=1
    )

    try:
        source_df.to_excel(output_file, index=False)
        final_output = output_file
    except PermissionError:
        final_output = "data_with_subcategories.xlsx"
        source_df.to_excel(final_output, index=False)

    print("Subcategory column added and file saved as:", final_output)
    return source_df, final_output


if __name__ == "__main__":
    generate_subcategories()