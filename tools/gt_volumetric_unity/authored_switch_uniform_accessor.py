"""Source-free strict OpSwitch Uniform accessor calibration.

SPIR-V must be validated first. Read-only structure is not runtime
equivalence. The caller selector is only known from an exact preceding
same-block literal store to the whole Function root. An unknown selector
never supplies a selected return provenance. Original barriers untouched.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from tools.gt_volumetric_unity.authored_direct_call_boundary import Module, instructions, require

FIXTURE = """OpCapability Shader
OpMemoryModel Logical GLSL450
OpEntryPoint GLCompute %900 "main"
OpExecutionMode %900 LocalSize 1 1 1
OpDecorate %6 ArrayStride 16
OpDecorate %7 Block
OpMemberDecorate %7 0 Offset 0
OpMemberDecorate %7 1 Offset 384
OpMemberDecorate %7 1 ColMajor
OpMemberDecorate %7 1 MatrixStride 16
OpDecorate %30 DescriptorSet 0
OpDecorate %30 Binding 0
%1 = OpTypeVoid
%2 = OpTypeInt 32 0
%3 = OpTypeFloat 32
%4 = OpTypeVector %3 4
%5 = OpConstant %2 24
%6 = OpTypeArray %4 %5
%13 = OpTypeMatrix %4 4
%7 = OpTypeStruct %6 %13
%8 = OpTypePointer Uniform %7
%9 = OpTypePointer Uniform %4
%10 = OpTypePointer Uniform %3
%11 = OpTypePointer Function %2
%12 = OpTypePointer Private %3
%14 = OpTypeFunction %4 %11
%15 = OpTypeFunction %1
%20 = OpConstant %3 0
%21 = OpConstant %3 1
%22 = OpConstantComposite %4 %20 %20 %20 %20
%23 = OpConstantNull %4
%30 = OpVariable %8 Uniform
%31 = OpVariable %12 Private %20
%40 = OpConstant %2 0
%41 = OpConstant %2 1
%42 = OpConstant %2 2
%43 = OpConstant %2 3
%44 = OpConstant %2 4
%45 = OpConstant %2 5
%46 = OpConstant %2 6
%47 = OpConstant %2 7
%48 = OpConstant %2 8
%49 = OpConstant %2 9
%50 = OpConstant %2 10
%51 = OpConstant %2 11
%52 = OpConstant %2 12
%53 = OpConstant %2 13
%54 = OpConstant %2 14
%55 = OpConstant %2 15
%56 = OpConstant %2 16
%57 = OpConstant %2 17
%58 = OpConstant %2 18
%59 = OpConstant %2 19
%60 = OpConstant %2 20
%61 = OpConstant %2 21
%62 = OpConstant %2 22
%63 = OpConstant %2 23
%64 = OpConstant %2 99
%65 = OpConstant %2 4294967295
%70 = OpFunction %4 None %14
%71 = OpFunctionParameter %11
%72 = OpLabel
OpReturnValue %22
OpFunctionEnd
%1000 = OpFunction %4 None %14
%1001 = OpFunctionParameter %11
%1002 = OpLabel
%1003 = OpLoad %2 %1001
OpSelectionMerge %1004 None
OpSwitch %1003 %1005 0 %1010 1 %1011 2 %1012 3 %1013
%1010 = OpLabel
%1050 = OpAccessChain %10 %30 %41 %40 %40
%1051 = OpLoad %3 %1050
%1052 = OpAccessChain %10 %30 %41 %40 %41
%1053 = OpLoad %3 %1052
%1054 = OpAccessChain %10 %30 %41 %40 %42
%1055 = OpLoad %3 %1054
%1056 = OpAccessChain %10 %30 %41 %40 %43
%1057 = OpLoad %3 %1056
%1058 = OpCompositeConstruct %4 %1051 %1053 %1055 %1057
OpReturnValue %1058
%1011 = OpLabel
%1062 = OpAccessChain %10 %30 %41 %41 %40
%1063 = OpLoad %3 %1062
%1064 = OpAccessChain %10 %30 %41 %41 %41
%1065 = OpLoad %3 %1064
%1066 = OpAccessChain %10 %30 %41 %41 %42
%1067 = OpLoad %3 %1066
%1068 = OpAccessChain %10 %30 %41 %41 %43
%1069 = OpLoad %3 %1068
%1070 = OpCompositeConstruct %4 %1063 %1065 %1067 %1069
OpReturnValue %1070
%1012 = OpLabel
%1074 = OpAccessChain %10 %30 %41 %42 %40
%1075 = OpLoad %3 %1074
%1076 = OpAccessChain %10 %30 %41 %42 %41
%1077 = OpLoad %3 %1076
%1078 = OpAccessChain %10 %30 %41 %42 %42
%1079 = OpLoad %3 %1078
%1080 = OpAccessChain %10 %30 %41 %42 %43
%1081 = OpLoad %3 %1080
%1082 = OpCompositeConstruct %4 %1075 %1077 %1079 %1081
OpReturnValue %1082
%1013 = OpLabel
%1086 = OpAccessChain %10 %30 %41 %43 %40
%1087 = OpLoad %3 %1086
%1088 = OpAccessChain %10 %30 %41 %43 %41
%1089 = OpLoad %3 %1088
%1090 = OpAccessChain %10 %30 %41 %43 %42
%1091 = OpLoad %3 %1090
%1092 = OpAccessChain %10 %30 %41 %43 %43
%1093 = OpLoad %3 %1092
%1094 = OpCompositeConstruct %4 %1087 %1089 %1091 %1093
OpReturnValue %1094
%1005 = OpLabel
OpReturnValue %23
%1004 = OpLabel
OpUnreachable
OpFunctionEnd
%1400 = OpFunction %4 None %14
%1401 = OpFunctionParameter %11
%1402 = OpLabel
%1403 = OpLoad %2 %1401
OpSelectionMerge %1404 None
OpSwitch %1403 %1405 0 %1410 1 %1411 2 %1412 3 %1413 4 %1414 5 %1415 6 %1416 7 %1417 8 %1418 9 %1419 10 %1420 11 %1421 12 %1422 13 %1423 14 %1424 15 %1425 16 %1426 17 %1427 18 %1428 19 %1429 20 %1430
%1410 = OpLabel
%1450 = OpAccessChain %10 %30 %40 %40 %40
%1451 = OpLoad %3 %1450
%1452 = OpAccessChain %10 %30 %40 %40 %41
%1453 = OpLoad %3 %1452
%1454 = OpAccessChain %10 %30 %40 %40 %42
%1455 = OpLoad %3 %1454
%1456 = OpAccessChain %10 %30 %40 %40 %43
%1457 = OpLoad %3 %1456
%1458 = OpCompositeConstruct %4 %1451 %1453 %1455 %1457
OpReturnValue %1458
%1411 = OpLabel
%1462 = OpAccessChain %10 %30 %40 %41 %40
%1463 = OpLoad %3 %1462
%1464 = OpAccessChain %10 %30 %40 %41 %41
%1465 = OpLoad %3 %1464
%1466 = OpAccessChain %10 %30 %40 %41 %42
%1467 = OpLoad %3 %1466
%1468 = OpAccessChain %10 %30 %40 %41 %43
%1469 = OpLoad %3 %1468
%1470 = OpCompositeConstruct %4 %1463 %1465 %1467 %1469
OpReturnValue %1470
%1412 = OpLabel
%1474 = OpAccessChain %10 %30 %40 %42 %40
%1475 = OpLoad %3 %1474
%1476 = OpAccessChain %10 %30 %40 %42 %41
%1477 = OpLoad %3 %1476
%1478 = OpAccessChain %10 %30 %40 %42 %42
%1479 = OpLoad %3 %1478
%1480 = OpAccessChain %10 %30 %40 %42 %43
%1481 = OpLoad %3 %1480
%1482 = OpCompositeConstruct %4 %1475 %1477 %1479 %1481
OpReturnValue %1482
%1413 = OpLabel
%1486 = OpAccessChain %10 %30 %40 %43 %40
%1487 = OpLoad %3 %1486
%1488 = OpAccessChain %10 %30 %40 %43 %41
%1489 = OpLoad %3 %1488
%1490 = OpAccessChain %10 %30 %40 %43 %42
%1491 = OpLoad %3 %1490
%1492 = OpAccessChain %10 %30 %40 %43 %43
%1493 = OpLoad %3 %1492
%1494 = OpCompositeConstruct %4 %1487 %1489 %1491 %1493
OpReturnValue %1494
%1414 = OpLabel
%1498 = OpAccessChain %10 %30 %40 %44 %40
%1499 = OpLoad %3 %1498
%1500 = OpAccessChain %10 %30 %40 %44 %41
%1501 = OpLoad %3 %1500
%1502 = OpAccessChain %10 %30 %40 %44 %42
%1503 = OpLoad %3 %1502
%1504 = OpAccessChain %10 %30 %40 %44 %43
%1505 = OpLoad %3 %1504
%1506 = OpCompositeConstruct %4 %1499 %1501 %1503 %1505
OpReturnValue %1506
%1415 = OpLabel
%1510 = OpAccessChain %10 %30 %40 %45 %40
%1511 = OpLoad %3 %1510
%1512 = OpAccessChain %10 %30 %40 %45 %41
%1513 = OpLoad %3 %1512
%1514 = OpAccessChain %10 %30 %40 %45 %42
%1515 = OpLoad %3 %1514
%1516 = OpAccessChain %10 %30 %40 %45 %43
%1517 = OpLoad %3 %1516
%1518 = OpCompositeConstruct %4 %1511 %1513 %1515 %1517
OpReturnValue %1518
%1416 = OpLabel
%1522 = OpAccessChain %10 %30 %40 %46 %40
%1523 = OpLoad %3 %1522
%1524 = OpAccessChain %10 %30 %40 %46 %41
%1525 = OpLoad %3 %1524
%1526 = OpAccessChain %10 %30 %40 %46 %42
%1527 = OpLoad %3 %1526
%1528 = OpAccessChain %10 %30 %40 %46 %43
%1529 = OpLoad %3 %1528
%1530 = OpCompositeConstruct %4 %1523 %1525 %1527 %1529
OpReturnValue %1530
%1417 = OpLabel
%1534 = OpAccessChain %10 %30 %40 %47 %40
%1535 = OpLoad %3 %1534
%1536 = OpAccessChain %10 %30 %40 %47 %41
%1537 = OpLoad %3 %1536
%1538 = OpAccessChain %10 %30 %40 %47 %42
%1539 = OpLoad %3 %1538
%1540 = OpAccessChain %10 %30 %40 %47 %43
%1541 = OpLoad %3 %1540
%1542 = OpCompositeConstruct %4 %1535 %1537 %1539 %1541
OpReturnValue %1542
%1418 = OpLabel
%1546 = OpAccessChain %10 %30 %40 %48 %40
%1547 = OpLoad %3 %1546
%1548 = OpAccessChain %10 %30 %40 %48 %41
%1549 = OpLoad %3 %1548
%1550 = OpAccessChain %10 %30 %40 %48 %42
%1551 = OpLoad %3 %1550
%1552 = OpAccessChain %10 %30 %40 %48 %43
%1553 = OpLoad %3 %1552
%1554 = OpCompositeConstruct %4 %1547 %1549 %1551 %1553
OpReturnValue %1554
%1419 = OpLabel
%1558 = OpAccessChain %10 %30 %40 %49 %40
%1559 = OpLoad %3 %1558
%1560 = OpAccessChain %10 %30 %40 %49 %41
%1561 = OpLoad %3 %1560
%1562 = OpAccessChain %10 %30 %40 %49 %42
%1563 = OpLoad %3 %1562
%1564 = OpAccessChain %10 %30 %40 %49 %43
%1565 = OpLoad %3 %1564
%1566 = OpCompositeConstruct %4 %1559 %1561 %1563 %1565
OpReturnValue %1566
%1420 = OpLabel
%1570 = OpAccessChain %10 %30 %40 %50 %40
%1571 = OpLoad %3 %1570
%1572 = OpAccessChain %10 %30 %40 %50 %41
%1573 = OpLoad %3 %1572
%1574 = OpAccessChain %10 %30 %40 %50 %42
%1575 = OpLoad %3 %1574
%1576 = OpAccessChain %10 %30 %40 %50 %43
%1577 = OpLoad %3 %1576
%1578 = OpCompositeConstruct %4 %1571 %1573 %1575 %1577
OpReturnValue %1578
%1421 = OpLabel
%1582 = OpAccessChain %10 %30 %40 %51 %40
%1583 = OpLoad %3 %1582
%1584 = OpAccessChain %10 %30 %40 %51 %41
%1585 = OpLoad %3 %1584
%1586 = OpAccessChain %10 %30 %40 %51 %42
%1587 = OpLoad %3 %1586
%1588 = OpAccessChain %10 %30 %40 %51 %43
%1589 = OpLoad %3 %1588
%1590 = OpCompositeConstruct %4 %1583 %1585 %1587 %1589
OpReturnValue %1590
%1422 = OpLabel
%1594 = OpAccessChain %10 %30 %40 %52 %40
%1595 = OpLoad %3 %1594
%1596 = OpAccessChain %10 %30 %40 %52 %41
%1597 = OpLoad %3 %1596
%1598 = OpAccessChain %10 %30 %40 %52 %42
%1599 = OpLoad %3 %1598
%1600 = OpAccessChain %10 %30 %40 %52 %43
%1601 = OpLoad %3 %1600
%1602 = OpCompositeConstruct %4 %1595 %1597 %1599 %1601
OpReturnValue %1602
%1423 = OpLabel
%1606 = OpAccessChain %10 %30 %40 %53 %40
%1607 = OpLoad %3 %1606
%1608 = OpAccessChain %10 %30 %40 %53 %41
%1609 = OpLoad %3 %1608
%1610 = OpAccessChain %10 %30 %40 %53 %42
%1611 = OpLoad %3 %1610
%1612 = OpAccessChain %10 %30 %40 %53 %43
%1613 = OpLoad %3 %1612
%1614 = OpCompositeConstruct %4 %1607 %1609 %1611 %1613
OpReturnValue %1614
%1424 = OpLabel
%1618 = OpAccessChain %10 %30 %40 %54 %40
%1619 = OpLoad %3 %1618
%1620 = OpAccessChain %10 %30 %40 %54 %41
%1621 = OpLoad %3 %1620
%1622 = OpAccessChain %10 %30 %40 %54 %42
%1623 = OpLoad %3 %1622
%1624 = OpAccessChain %10 %30 %40 %54 %43
%1625 = OpLoad %3 %1624
%1626 = OpCompositeConstruct %4 %1619 %1621 %1623 %1625
OpReturnValue %1626
%1425 = OpLabel
%1630 = OpAccessChain %10 %30 %40 %55 %40
%1631 = OpLoad %3 %1630
%1632 = OpAccessChain %10 %30 %40 %55 %41
%1633 = OpLoad %3 %1632
%1634 = OpAccessChain %10 %30 %40 %55 %42
%1635 = OpLoad %3 %1634
%1636 = OpAccessChain %10 %30 %40 %55 %43
%1637 = OpLoad %3 %1636
%1638 = OpCompositeConstruct %4 %1631 %1633 %1635 %1637
OpReturnValue %1638
%1426 = OpLabel
%1642 = OpAccessChain %10 %30 %40 %56 %40
%1643 = OpLoad %3 %1642
%1644 = OpAccessChain %10 %30 %40 %56 %41
%1645 = OpLoad %3 %1644
%1646 = OpAccessChain %10 %30 %40 %56 %42
%1647 = OpLoad %3 %1646
%1648 = OpAccessChain %10 %30 %40 %56 %43
%1649 = OpLoad %3 %1648
%1650 = OpCompositeConstruct %4 %1643 %1645 %1647 %1649
OpReturnValue %1650
%1427 = OpLabel
%1654 = OpAccessChain %10 %30 %40 %57 %40
%1655 = OpLoad %3 %1654
%1656 = OpAccessChain %10 %30 %40 %57 %41
%1657 = OpLoad %3 %1656
%1658 = OpAccessChain %10 %30 %40 %57 %42
%1659 = OpLoad %3 %1658
%1660 = OpAccessChain %10 %30 %40 %57 %43
%1661 = OpLoad %3 %1660
%1662 = OpCompositeConstruct %4 %1655 %1657 %1659 %1661
OpReturnValue %1662
%1428 = OpLabel
%1666 = OpAccessChain %10 %30 %40 %58 %40
%1667 = OpLoad %3 %1666
%1668 = OpAccessChain %10 %30 %40 %58 %41
%1669 = OpLoad %3 %1668
%1670 = OpAccessChain %10 %30 %40 %58 %42
%1671 = OpLoad %3 %1670
%1672 = OpAccessChain %10 %30 %40 %58 %43
%1673 = OpLoad %3 %1672
%1674 = OpCompositeConstruct %4 %1667 %1669 %1671 %1673
OpReturnValue %1674
%1429 = OpLabel
%1678 = OpAccessChain %10 %30 %40 %59 %40
%1679 = OpLoad %3 %1678
%1680 = OpAccessChain %10 %30 %40 %59 %41
%1681 = OpLoad %3 %1680
%1682 = OpAccessChain %10 %30 %40 %59 %42
%1683 = OpLoad %3 %1682
%1684 = OpAccessChain %10 %30 %40 %59 %43
%1685 = OpLoad %3 %1684
%1686 = OpCompositeConstruct %4 %1679 %1681 %1683 %1685
OpReturnValue %1686
%1430 = OpLabel
%1690 = OpAccessChain %10 %30 %40 %60 %40
%1691 = OpLoad %3 %1690
%1692 = OpAccessChain %10 %30 %40 %60 %41
%1693 = OpLoad %3 %1692
%1694 = OpAccessChain %10 %30 %40 %60 %42
%1695 = OpLoad %3 %1694
%1696 = OpAccessChain %10 %30 %40 %60 %43
%1697 = OpLoad %3 %1696
%1698 = OpCompositeConstruct %4 %1691 %1693 %1695 %1697
OpReturnValue %1698
%1405 = OpLabel
OpReturnValue %23
%1404 = OpLabel
OpUnreachable
OpFunctionEnd
%1800 = OpFunction %4 None %14
%1801 = OpFunctionParameter %11
%1802 = OpLabel
%1803 = OpLoad %2 %1801
OpSelectionMerge %1804 None
OpSwitch %1803 %1805 0 %1810 1 %1811
%1810 = OpLabel
%1850 = OpAccessChain %9 %30 %40 %40
%1851 = OpLoad %4 %1850
OpReturnValue %1851
%1811 = OpLabel
%1862 = OpAccessChain %9 %30 %40 %41
%1863 = OpLoad %4 %1862
OpReturnValue %1863
%1805 = OpLabel
OpUnreachable
%1804 = OpLabel
OpUnreachable
OpFunctionEnd
%2200 = OpFunction %4 None %14
%2201 = OpFunctionParameter %11
%2202 = OpLabel
%2203 = OpLoad %2 %2201
OpSelectionMerge %2204 None
OpSwitch %2203 %2205 0 %2210 1 %2211
%2210 = OpLabel
%2250 = OpAccessChain %9 %30 %40 %40
%2251 = OpLoad %4 %2250
OpReturnValue %2251
%2211 = OpLabel
%2262 = OpAccessChain %9 %30 %40 %2203
%2263 = OpLoad %4 %2262
OpReturnValue %2263
%2205 = OpLabel
OpReturnValue %23
%2204 = OpLabel
OpUnreachable
OpFunctionEnd
%2600 = OpFunction %4 None %14
%2601 = OpFunctionParameter %11
%2602 = OpLabel
%2603 = OpLoad %2 %2601
OpSelectionMerge %2604 None
OpSwitch %2603 %2605 0 %2610 1 %2611
%2610 = OpLabel
%2650 = OpAccessChain %9 %30 %40 %40
%2651 = OpLoad %4 %2650
OpReturnValue %2651
%2611 = OpLabel
OpStore %31 %21
%2662 = OpAccessChain %9 %30 %40 %41
%2663 = OpLoad %4 %2662
OpReturnValue %2663
%2605 = OpLabel
OpReturnValue %23
%2604 = OpLabel
OpUnreachable
OpFunctionEnd
%3000 = OpFunction %4 None %14
%3001 = OpFunctionParameter %11
%3002 = OpLabel
%3003 = OpLoad %2 %3001
OpSelectionMerge %3004 None
OpSwitch %3003 %3005 0 %3010 1 %3011
%3010 = OpLabel
%3050 = OpAccessChain %9 %30 %40 %40
%3051 = OpLoad %4 %3050
OpReturnValue %3051
%3011 = OpLabel
OpStore %3001 %41
%3062 = OpAccessChain %9 %30 %40 %41
%3063 = OpLoad %4 %3062
OpReturnValue %3063
%3005 = OpLabel
OpReturnValue %23
%3004 = OpLabel
OpUnreachable
OpFunctionEnd
%3400 = OpFunction %4 None %14
%3401 = OpFunctionParameter %11
%3402 = OpLabel
%3403 = OpLoad %2 %3401
OpSelectionMerge %3404 None
OpSwitch %3403 %3405 0 %3410 1 %3411
%3410 = OpLabel
%3450 = OpAccessChain %9 %30 %40 %40
%3451 = OpLoad %4 %3450
OpReturnValue %3451
%3411 = OpLabel
%3462 = OpFunctionCall %4 %70 %3401
OpReturnValue %3462
%3405 = OpLabel
OpReturnValue %23
%3404 = OpLabel
OpUnreachable
OpFunctionEnd
%3800 = OpFunction %4 None %14
%3801 = OpFunctionParameter %11
%3802 = OpLabel
%3803 = OpLoad %2 %3801
OpSelectionMerge %3804 None
OpSwitch %3803 %3805 0 %3810 1 %3811
%3810 = OpLabel
%3850 = OpAccessChain %9 %30 %40 %40
%3851 = OpLoad %4 %3850
OpReturnValue %3851
%3811 = OpLabel
%3862 = OpAccessChain %9 %30 %40 %41
%3863 = OpLoad %4 %3862
%3864 = OpFAdd %4 %3863 %22
OpReturnValue %3864
%3805 = OpLabel
OpReturnValue %23
%3804 = OpLabel
OpUnreachable
OpFunctionEnd
%4200 = OpFunction %4 None %14
%4201 = OpFunctionParameter %11
%4202 = OpLabel
%4203 = OpLoad %2 %4201
OpSelectionMerge %4204 None
OpSwitch %4203 %4205 0 %4210 1 %4211
%4210 = OpLabel
%4250 = OpAccessChain %9 %30 %40 %40
%4251 = OpLoad %4 %4250
OpReturnValue %4251
%4211 = OpLabel
%4262 = OpAccessChain %9 %30 %40 %41
%4263 = OpLoad %4 %4262 Aligned 16
OpReturnValue %4263
%4205 = OpLabel
OpReturnValue %23
%4204 = OpLabel
OpUnreachable
OpFunctionEnd
%4600 = OpFunction %4 None %14
%4601 = OpFunctionParameter %11
%4602 = OpLabel
%4603 = OpLoad %2 %4601
OpSelectionMerge %4604 None
OpSwitch %4603 %4605 0 %4610 4294967295 %4611
%4610 = OpLabel
%4650 = OpAccessChain %9 %30 %40 %40
%4651 = OpLoad %4 %4650
OpReturnValue %4651
%4611 = OpLabel
%4662 = OpAccessChain %9 %30 %40 %41
%4663 = OpLoad %4 %4662
OpReturnValue %4663
%4605 = OpLabel
OpReturnValue %23
%4604 = OpLabel
OpUnreachable
OpFunctionEnd
%900 = OpFunction %1 None %15
%901 = OpLabel
%902 = OpVariable %11 Function
%903 = OpVariable %11 Function
OpStore %903 %41
OpStore %902 %42
%920 = OpFunctionCall %4 %1000 %902
OpStore %902 %60
%921 = OpFunctionCall %4 %1400 %902
OpStore %902 %64
%922 = OpFunctionCall %4 %1000 %902
%923 = OpFunctionCall %4 %1000 %902
%904 = OpLoad %2 %903
OpStore %902 %904
%924 = OpFunctionCall %4 %1000 %902
OpStore %902 %41
%925 = OpFunctionCall %4 %1800 %902
OpStore %902 %64
%926 = OpFunctionCall %4 %1800 %902
%927 = OpFunctionCall %4 %1800 %902
OpStore %902 %40
%928 = OpFunctionCall %4 %2200 %902
OpStore %902 %40
%929 = OpFunctionCall %4 %2600 %902
OpStore %902 %40
%930 = OpFunctionCall %4 %3000 %902
OpStore %902 %40
%931 = OpFunctionCall %4 %3400 %902
OpStore %902 %40
%932 = OpFunctionCall %4 %3800 %902
OpStore %902 %40
%933 = OpFunctionCall %4 %4200 %902
OpStore %902 %65
%934 = OpFunctionCall %4 %4600 %902
OpReturn
OpFunctionEnd
"""

class SwitchModule(Module):
    def __init__(self,rows):
        super().__init__(rows)
        self.rows=rows
        self.int_constants={};self.float_constants={};self.vectors={}
        self.globals={};self.decorations={};self.member_decorations={}
        owner=None
        for op,a in rows:
            if op==54:owner=a[1]
            elif op==56:owner=None
            elif op in (65,66):
                require(len(a)>=4 and a[1] not in self.values,"chain_definition")
                self.values[a[1]]=a[0]
            elif owner is None and op==59:
                require(len(a)>=3,"global_definition")
                self.globals[a[1]]=(a[0],a[2],len(a))
            elif owner is None and op==43 and len(a)==3:
                if self.int32(a[0]):self.int_constants[a[1]]=(a[0],a[2])
                if self.width(a[0])==1:self.float_constants[a[1]]=a[0]
            elif owner is None and op in (44,46):
                self.vectors[a[1]]=(op,a)
            elif op==71 and len(a)>=2:
                self.decorations.setdefault(a[0],[]).append(a[1:])
            elif op==72 and len(a)>=3:
                self.member_decorations.setdefault((a[0],a[1]),[]).append(a[2:])

    def int32(self,t):
        op,a=self.types.get(t,(0,()))
        return op==21 and len(a)==2 and a[0]==32 and a[1] in (0,1)

    def uniform_root(self,p):
        t,sc,n=self.globals.get(p,(None,None,None))
        op,a=self.types.get(t,(0,()))
        if sc!=2 or n!=3 or op!=32 or len(a)!=2 or a[0]!=2:return None
        st=a[1];kind,_=self.types.get(st,(0,()))
        dec=self.decorations.get(st,[])
        if kind!=30 or dec.count((2,))!=1 or any(x[0]==3 for x in dec):return None
        root_dec=self.decorations.get(p,[])
        for k in (33,34):
            if len([x for x in root_dec if x[0]==k and len(x)==2])!=1:return None
        # No pointer alias/volatile/coherent decorations admitted.
        if any(x[0] not in (33,34) for x in root_dec):return None
        return st

    def child(self,t,index):
        op,a=self.types.get(t,(0,()))
        if op==30:
            return a[index] if index<len(a) else None
        if op in (23,24) and len(a)==2:
            return a[0] if index<a[1] else None
        if op==28 and len(a)==2:
            n=self.int_constants.get(a[1])
            if n is not None and 0<n[1]<=4096 and index<n[1]:return a[0]
        return None

    def constant_lanes(self,id_):
        if id_ in self.float_constants:return (self.float_constants[id_],[["constant",id_,0]])
        if id_ not in self.vectors:return None
        op,a=self.vectors[id_];t=a[0];w=self.width(t)
        if w not in (2,3,4):return None
        if op==46 and len(a)==2:return t,[["constant",id_,i] for i in range(w)]
        element=self.types[t][1][0]
        if op==44 and len(a)==w+2 and all(self.float_constants.get(x)==element for x in a[2:]):
            return t,[["constant",x,0] for x in a[2:]]
        return None


def selector_at_call(m,caller,call,actual,t):
    body=m.functions[caller][1]
    ids=[i for i,(op,a) in enumerate(body) if op==57 and tuple(a)==tuple(call)]
    if len(ids)!=1:return "call_site_unresolved",None
    i=ids[0]
    roots={a[1]:a[0] for op,a in body[:i] if op==59 and len(a)==3 and a[2]==7}
    if roots.get(actual)!=m.values.get(actual):return "unsupported_actual_pointer_root",None
    for op,a in reversed(body[:i]):
        if op==248:break
        if op==62:
            if len(a)!=2 or a[0] not in roots:return "unknown_prior_effect",None
            if a[0]!=actual:continue
            c=m.int_constants.get(a[1])
            if c is not None and c[0]==t:return "literal_same_block_store",c[1]
            return "nonliteral_store",None
        if op==59 and len(a)==3 and a[2]==7:continue
        if op==61 and len(a)==3:continue
        return "unknown_prior_effect",None
    return "no_prior_same_block_store",None


def classify(m,caller,call):
    def reject(reason):
        return dict(classification=reason,observation=None)
    if len(call)<3:return reject("invalid_call")
    ret,cid,fn,*args=call;sig=m.signature(fn)
    if sig is None or caller not in m.functions:return reject("unresolved_signature")
    rt,params,body=sig
    if ret!=rt or len(params)!=1 or len(args)!=1 or m.values.get(args[0])!=params[0][0]:
        return reject("call_type_mismatch")
    pt,formal=params[0];op,a=m.types.get(pt,(0,()))
    if op!=32 or len(a)!=2 or a[0]!=7 or not m.int32(a[1]):return reject("selector_pointer_type")
    it=a[1];actual=args[0]
    if m.width(ret) not in (2,3,4) or len(body)>4096:return reject("return_or_body_bound")
    selector_reason,selector=selector_at_call(m,caller,call,actual,it)
    if selector_reason in ("call_site_unresolved","unsupported_actual_pointer_root"):return reject(selector_reason)
    blocks={};label=None
    for op,a in body:
        if op==248:
            if len(a)!=1 or a[0] in blocks:return reject("invalid_label")
            label=a[0];blocks[label]=[]
        elif label is None:return reject("missing_label")
        else:blocks[label].append((op,a))
    if not 3<=len(blocks)<=64:return reject("block_bound")
    entry=next(iter(blocks));start=blocks[entry]
    if len(start)!=3 or start[0][0]!=61 or start[1][0]!=247 or start[2][0]!=251:return reject("unsupported_switch_entry")
    load,merge,sw=[x[1] for x in start]
    if len(load)!=3 or load[0]!=it or load[2]!=formal or len(merge)!=2 or merge[1]!=0:
        return reject("selector_or_merge")
    if len(sw)<4 or len(sw)%2 or sw[0]!=load[1]:return reject("switch_shape")
    mid,default=merge[0],sw[1]
    pairs=list(zip(sw[2::2],sw[3::2],strict=True));cases=dict(pairs)
    if len(cases)!=len(pairs):return reject("duplicate_case")
    targets={default,*cases.values()}
    if entry in targets or mid in targets or set(blocks)!={entry,mid,*targets}:
        return reject("switch_target_population")
    if blocks[mid]!=[(255,())]:return reject("merge_not_unreachable")
    returns={};counts={}
    for k in targets:
        rows=blocks[k]
        if not rows:return reject("empty_arm")
        if rows==[(255,())]:
            if k!=default:return reject("unreachable_case")
            returns[k]=None;counts[k]=0;continue
        if rows[-1][0]!=254 or len(rows[-1][1])!=1:return reject("arm_return")
        paths={};env={};reads=0
        for op,a in rows[:-1]:
            if op==57:return reject("nested_call")
            if op==62:return reject("memory_write")
            if op in (65,66):
                if len(a)<4 or len(a)>11:return reject("access_chain_bound")
                t,id_,base,*indices=a
                if id_ in paths:return reject("duplicate_chain")
                if base in paths:root,path,ty=paths[base]
                else:
                    ty=m.uniform_root(base);root=base;path=()
                    if ty is None:return reject("nonuniform_root")
                if len(path)+len(indices)>8:return reject("access_chain_bound")
                for index in indices:
                    c=m.int_constants.get(index)
                    if c is None:return reject("dynamic_access_index")
                    ty=m.child(ty,c[1])
                    if ty is None:return reject("out_of_bounds_access_index")
                    path=path+(c[1],)
                if m.types.get(t)!=(32,(2,ty)) or m.values.get(id_)!=t:
                    return reject("access_chain_type")
                paths[id_]=(root,path,ty)
            elif op==61:
                if len(a)!=3:return reject("memory_operand")
                t,id_,p=a
                if p not in paths or id_ in env:return reject("unknown_load_root_or_id")
                root,path,ty=paths[p];w=m.width(t)
                if t!=ty or w is None:return reject("load_type")
                lanes=[["uniform",root,list(path+(i,))] for i in range(w)] if w>1 else [["uniform",root,list(path)]]
                env[id_]=(t,lanes);reads+=1
            elif op==80:
                if len(a)<3:return reject("construct_shape")
                t,id_,*xs=a;w=m.width(t)
                if w not in (2,3,4) or len(xs)!=w or id_ in env:return reject("construct_shape")
                element=m.types[t][1][0];vals=[env.get(x) or m.constant_lanes(x) for x in xs]
                if any(v is None or v[0]!=element or len(v[1])!=1 for v in vals):return reject("construct_type")
                env[id_]=(t,[v[1][0] for v in vals])
            elif op==81:
                if len(a)!=4:return reject("extract_shape")
                t,id_,x,index=a;v=env.get(x) or m.constant_lanes(x)
                if id_ in env or v is None or m.width(v[0]) not in (2,3,4) or m.types[v[0]][1][0]!=t or index>=len(v[1]):
                    return reject("extract_type")
                env[id_]=(t,[v[1][index]])
            elif op==83:
                if len(a)!=3:return reject("copy_shape")
                t,id_,x=a;v=env.get(x) or m.constant_lanes(x)
                if id_ in env or v is None or t!=v[0]:return reject("copy_type")
                env[id_]=v
            else:return reject("unsupported_opcode")
        x=rows[-1][1][0];v=env.get(x) or m.constant_lanes(x)
        if v is None or v[0]!=ret or len(v[1])!=m.width(ret):return reject("return_type_or_value")
        returns[k]=v[1];counts[k]=reads
    # All reachable case bodies checked, including unselected arms.
    selected_kind="unknown_selector";selected=None
    if selector is not None:
        target=cases.get(selector,default)
        selected_kind="case" if selector in cases else "default"
        selected=returns[target]
        if selected is None:selected_kind="unreachable_default"
    return dict(classification="read_only_switch_structure",observation=dict(
        selector_evidence=selector_reason,selector_bits=selector,
        case_count=len(cases),block_count=len(blocks),
        uniform_load_count=sum(counts.values()),
        case_lanes={str(i):returns[k] for i,k in sorted(cases.items())},
        default_lanes=returns[default],all_switch_targets_return=all(v is not None for v in returns.values()),
        selected_kind=selected_kind,selected_return_lanes=selected,
        selected_return_provenance_admitted=selected is not None,
        callee_memory_write_free_in_whitelist=True))


def calibrate(raw):
    m=SwitchModule(instructions(raw));calls={a[1]:a for op,a in m.functions[900][1] if op==57}
    require(set(calls)==set(range(920,935)),"call_population")
    out={str(i):classify(m,900,a) for i,a in calls.items()}
    def obs(i):
        x=out[str(i)]
        require(x["classification"]=="read_only_switch_structure","admit_"+str(i)+":"+repr(x))
        return x["observation"]
    def lanes(member,index):return [["uniform",30,[member,index,j]] for j in range(4)]
    a=obs(920);require(a["case_count"]==4 and a["block_count"]==7 and a["uniform_load_count"]==16 and a["selected_return_lanes"]==lanes(1,2),"matrix_lanes")
    require(a["case_lanes"]=={str(i):lanes(1,i) for i in range(4)},"matrix_cases")
    b=obs(921);require(b["case_count"]==21 and b["block_count"]==24 and b["uniform_load_count"]==84 and b["selected_return_lanes"]==lanes(0,20),"array_lanes")
    require(b["case_lanes"]=={str(i):lanes(0,i) for i in range(21)},"array_cases")
    c=obs(922);require(c["selected_kind"]=="default" and c["selected_return_lanes"]==[["constant",23,i] for i in range(4)],"default_return")
    for i,reason in ((923,"unknown_prior_effect"),(924,"nonliteral_store"),(927,"unknown_prior_effect")):
        q=obs(i);require(q["selector_evidence"]==reason and q["selected_kind"]=="unknown_selector" and q["selected_return_lanes"] is None,"unknown_"+str(i))
    q=obs(925);require(q["selected_return_lanes"]==lanes(0,1) and not q["all_switch_targets_return"],"known_case_unreachable_default")
    q=obs(926);require(q["selected_kind"]=="unreachable_default" and q["selected_return_lanes"] is None,"unreachable_default")
    for i,reason in {928:"dynamic_access_index",929:"memory_write",930:"memory_write",931:"nested_call",932:"unsupported_opcode",933:"memory_operand"}.items():
        require(out[str(i)]==dict(classification=reason,observation=None),"reject_"+str(i)+":"+repr(out[str(i)]))
    q=obs(934);require(q["selector_bits"]==4294967295 and q["selected_return_lanes"]==lanes(0,1),"literal_bits")
    # Malformed parser controls, not valid binary assertions.
    for row,reason in [((4,920,9999,902),"unresolved_signature"),
                       ((4,920,1000,30),"call_type_mismatch"),
                       ((4,920,1000,903),"call_site_unresolved"),
                       ((4,920),"invalid_call")]:
        require(classify(m,900,row)==dict(classification=reason,observation=None),"malformed_call")
    # Mutate the selector case literal to duplicate one existing literal.
    f=m.functions[1000][1]
    j=next(i for i,(op,_) in enumerate(f) if op==251)
    old=f[j];a=list(old[1]);a[4]=a[2];f[j]=(251,tuple(a))
    require(classify(m,900,calls[920])==dict(classification="duplicate_case",observation=None),"duplicate_case")
    f[j]=old
    admitted=sum(x["classification"]=="read_only_switch_structure" for x in out.values())
    selected=sum(x["observation"] is not None and x["observation"]["selected_return_provenance_admitted"] for x in out.values())
    require((admitted,selected)==(9,5),"aggregate")
    return dict(status="AUTHORED_SWITCH_UNIFORM_ACCESSOR_PASS",valid_calls=15,malformed_controls=5,
                read_only_structure_admitted=admitted,rejected=15-admitted,selected_provenance_admitted=selected,
                observations=out,target="vulkan1.1",original_read=False,original_tracer_changed=False,
                barrier_relaxation=False,runtime=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser();p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="gt-switch-uniform-") as d:
        s=Path(d)/"fixture.spvasm";b=Path(d)/"fixture.spv"
        s.write_text(FIXTURE,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(s),"-o",str(b)],check=True)
        subprocess.run(["spirv-val","--target-env","vulkan1.1",str(b)],check=True)
        o=calibrate(b.read_bytes())
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_SWITCH_UNIFORM_ACCESSOR "+json.dumps(o,sort_keys=True))

if __name__=="__main__":
    main()
