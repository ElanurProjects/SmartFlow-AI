
.data
    title: .asciiz "\n========== SMARTFLOW AI ==========\nMIPS ASSEMBLY RISK CLASSIFIER\n"
    prompt: .asciiz "\nPython AI risk degerini girin (0-100): "

    result: .asciiz "\nAssembly risk sonucu: "
    level: .asciiz "\nRisk sinifi: "
    code_msg: .asciiz "\nAssembly sinif kodu: "

    low: .asciiz "DUSUK\n"
    medium: .asciiz "ORTA\n"
    high: .asciiz "YUKSEK\n"
    critical: .asciiz "KRITIK\n"

    invalid: .asciiz "\nHATA: Risk degeri 0-100 arasinda olmalidir!\n"

    report: .asciiz "\n--- MIPS REGISTER RAPORU ---\n"
    f20msg: .asciiz "$f20 - Korunan ondalikli risk: "
    t1msg: .asciiz "$t1 - Son kontrol esigi: "
    t3msg: .asciiz "$t3 - Risk sinif kodu: "
    newline: .asciiz "\n"

    zero_value: .float 0.0
    max_value: .float 100.0
    threshold_30: .float 30.0
    threshold_60: .float 60.0
    threshold_80: .float 80.0

.text
.globl main

main:
    li $v0, 4
    la $a0, title
    syscall

    li $v0, 4
    la $a0, prompt
    syscall

    # Ondalikli sayi oku
    li $v0, 6
    syscall

    # Orijinal riski koru
    mov.s $f20, $f0

    # Negatif kontrolu
    l.s $f2, zero_value
    c.lt.s $f20, $f2
    bc1t invalid_input
    nop

    # 100'den buyuk kontrolu
    l.s $f2, max_value
    c.lt.s $f2, $f20
    bc1t invalid_input
    nop

    # 0-29.99 = DUSUK
    l.s $f2, threshold_30
    li $t1, 30
    c.lt.s $f20, $f2
    bc1t low_level
    nop

    # 30-59.99 = ORTA
    l.s $f2, threshold_60
    li $t1, 60
    c.lt.s $f20, $f2
    bc1t medium_level
    nop

    # 60-79.99 = YUKSEK
    l.s $f2, threshold_80
    li $t1, 80
    c.lt.s $f20, $f2
    bc1t high_level
    nop

    # 80-100 = KRITIK
    li $t1, 80
    j critical_level
    nop

low_level:
    li $t3, 1
    la $s1, low
    j show_result
    nop

medium_level:
    li $t3, 2
    la $s1, medium
    j show_result
    nop

high_level:
    li $t3, 3
    la $s1, high
    j show_result
    nop

critical_level:
    li $t3, 4
    la $s1, critical
    j show_result
    nop

show_result:
    # Risk degeri
    li $v0, 4
    la $a0, result
    syscall

    li $v0, 2
    mov.s $f12, $f20
    syscall

    # Risk sinifi
    li $v0, 4
    la $a0, level
    syscall

    li $v0, 4
    move $a0, $s1
    syscall

    # Sinif kodu
    li $v0, 4
    la $a0, code_msg
    syscall

    li $v0, 1
    move $a0, $t3
    syscall

    # Register raporu
    li $v0, 4
    la $a0, report
    syscall

    li $v0, 4
    la $a0, f20msg
    syscall

    li $v0, 2
    mov.s $f12, $f20
    syscall

    li $v0, 4
    la $a0, newline
    syscall

    li $v0, 4
    la $a0, t1msg
    syscall

    li $v0, 1
    move $a0, $t1
    syscall

    li $v0, 4
    la $a0, newline
    syscall

    li $v0, 4
    la $a0, t3msg
    syscall

    li $v0, 1
    move $a0, $t3
    syscall

    li $v0, 4
    la $a0, newline
    syscall

    li $v0, 10
    syscall

invalid_input:
    li $v0, 4
    la $a0, invalid
    syscall

    li $v0, 10
    syscall



