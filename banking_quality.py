
# Software Quality Assessment of an Online Banking System
# Using McCall's and Boehm's Quality Models

print("==========================================")
print(" ONLINE BANKING SOFTWARE QUALITY ASSESSMENT")
print("==========================================")

# McCall's Quality Model
print("\n--- McCall's Quality Model ---")

mccall_factors = {
    "Correctness": 90,
    "Reliability": 85,
    "Efficiency": 80,
    "Integrity": 95,
    "Usability": 88
}

mccall_total = sum(mccall_factors.values())
mccall_average = mccall_total / len(mccall_factors)

for factor, score in mccall_factors.items():
    print(f"{factor}: {score}%")

print("McCall's Quality Score:", mccall_average, "%")


# Boehm's Quality Model
print("\n--- Boehm's Quality Model ---")

boehm_factors = {
    "Portability": 85,
    "Reliability": 90,
    "Efficiency": 80,
    "Usability": 88,
    "Testability": 85,
    "Maintainability": 90
}

boehm_total = sum(boehm_factors.values())
boehm_average = boehm_total / len(boehm_factors)

for factor, score in boehm_factors.items():
    print(f"{factor}: {score}%")

print("Boehm's Quality Score:", boehm_average, "%")


# Overall Quality Assessment
overall_score = (mccall_average + boehm_average) / 2

print("\n==========================================")
print("       FINAL QUALITY ASSESSMENT")
print("==========================================")

print("McCall's Score:", round(mccall_average, 2), "%")
print("Boehm's Score:", round(boehm_average, 2), "%")
print("Overall Quality:", round(overall_score, 2), "%")

if overall_score >= 90:
    print("Result: Excellent Quality")
elif overall_score >= 80:
    print("Result: Very Good Quality")
elif overall_score >= 70:
    print("Result: Good Quality")
elif overall_score >= 60:
    print("Result: Average Quality")
else:
    print("Result: Needs Improvement")
