"""The Hafs forms for Tilawati v2: for each Warsh word read differently in Hafs, the sounds around it read the Warsh
way and the Hafs way, so the app can tell when a reciter read it as in Hafs (فَلَا يَخَافُ read وَلَا, مَلِكِ read
مَالِكِ)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hafs_forms import build  # noqa: E402

KFGQPC = os.path.join(ROOT, "data", "raw", "kfgqpc")
INVENTORY = os.path.join(ROOT, "inventory", "riwayat-warsh-v0.json")


class HafsForms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = build(os.path.join(KFGQPC, "warshData_v10.json"), os.path.join(KFGQPC, "hafsData_v18.json"),
                        INVENTORY, surahs=[1, 2, 6, 7, 10, 11, 18, 37, 91, 92, 99, 112])
        cls.words = cls.out["words"]

    def test_a_word_of_another_letter(self):
        # 91:15 فَلَا (Hafs وَلَا), with the word after it on both sides.
        self.assertEqual(self.words["91:15:1"][:4], ["فaلAيaخAفu", "وaلAيaخAفu", "فaلA", "وaلA"])

    def test_a_madd_in_the_fatiha_numbered_as_the_engine_reads_it(self):
        # Warsh 1:3 is 1:4 for the engine (the basmala is its 1:1).
        warsh, hafs = self.words["1:4:1"][:2]
        self.assertEqual((warsh, hafs), ("مaلiكiيaومi", "مAلiكiيaومi"))

    def test_a_word_read_alike_is_not_listed(self):
        self.assertNotIn("1:4:2", self.words)

    def test_a_difference_the_model_cannot_hear_is_not_listed(self):
        # 6:20 أَئِنَّكُمْ: Warsh's eased hamza is heard as a hamza by today's model.
        self.assertFalse(any(k.startswith("6:20:") and "ءaءiنaكuم" in v[0] for k, v in self.words.items()))

    def test_the_hamza_kept_in_hafs(self):
        # 2:3 يُومِنُونَ (Hafs يُؤْمِنُونَ).
        warsh, hafs = next(v[:2] for k, v in self.words.items() if k.startswith("2:3:") and "يUمiنUن" in v[0])
        self.assertIn("يuءمiنUن", hafs)

    def test_the_hafs_stretch_reads_its_neighbours_the_hafs_way_across_another_ayah_division(self):
        # «لِيُرَوْا أَعْمَالَهُمْ»: Warsh's 99:7 begins there, Hafs's 99:6 goes on. The word before took the fatha of
        # naql in Warsh (لِيُرَوَ); read the Hafs way it has none (the user's take, 2026-12-08: never caught).
        self.assertEqual(self.out["words"]["99:7:2"][:2], ["لiيuرaوaعمAلaهuم", "لiيuرaوءaعمAلaهuم"])

    def test_a_neighbour_with_a_change_of_its_own_keeps_its_warsh_form(self):
        # «لَلَاخِرَةَ وَالُاولَىٰ» (92:13): each has its own naql, judged on its own. The Hafs stretch of والأولى puts
        # back only its own hamza: read with للآخرة right and والأولى the Hafs way, the reader is caught (the user, 2026-12-08).
        self.assertEqual(self.out["words"]["92:13:4"][:2], ["لaلAخiرaتaوaلUلA", "لaلAخiرaتaوaلءUلA"])
        self.assertEqual(self.out["words"]["92:13:3"][:2], ["لaنAلaلAخiرaتaوaلUلA", "لaنAلaلءAخiرaتaوaلUلA"])

    def test_a_naql_between_two_words_is_undone_whole_and_only_it(self):
        # The neighbour's piece at the edge it shares with the word reads the Hafs way (the naql undone whole), the rest
        # of it stays Warsh's: its own change (أرأيتم's ibdal and silat al-mim, كفؤا's hamza) is judged on its own word
        # (the reviews, 2026-12-08).
        w = self.out["words"]
        self.assertEqual(w["10:50:1"][:2], ["قuلaرAيتuمU", "قuلءaرAيتuمU"])
        self.assertEqual(w["112:4:5"][:2], ["كuفuءaنaحaد", "كuفuءaنءaحaد"])
        self.assertEqual(w["92:13:4"][:2], ["لaلAخiرaتaوaلUلA", "لaلAخiرaتaوaلءUلA"])
        self.assertEqual(w["2:5:5"][1], "سaوAءuنعaلaيهiمءAںذaرتaهuمU")  # the next word's edge unchanged: all Warsh's
        self.assertEqual(w["6:15:13"][1], "يuطعaمuقuلءiنiيa")  # إِنِّيَ keeps its nun and its ya al-idafa
        self.assertEqual(w["2:32:12"][1], "لaكuمUءiنIءaعلaمu")  # لَكُمُۥٓ keeps its silat al-mim
        self.assertEqual(w["2:139:13"][1], "نaصAرAقuلءaءaںتuمU")  # «قُلَ آنتُمُۥٓ»: both hamzas back, the silat kept
        self.assertEqual(w["2:268:8"][1], "لحiكمaتaفaقaدءUتiيa")  # «فَقَدُ اُوتِيَ»

    def test_a_ya_said_only_going_on_is_not_listed_at_an_ayah_end(self):
        # 37:56 لَتُرْدِينِ: Warsh's ya is said only going on into the next ayah; stopping, it reads as Hafs.
        self.assertNotIn("37:56:5", self.words)

    def test_each_word_says_which_rule_makes_the_difference(self):
        rule = {k: v[4] for k, v in self.words.items()}
        self.assertEqual(rule["91:15:1"], "farsh")  # فَلَا / وَلَا
        self.assertEqual(rule["1:4:1"], "farsh")  # مَلِكِ / مَالِكِ
        self.assertEqual(rule["2:2:2"], "ibdal")  # يُومِنُونَ / يُؤْمِنُونَ
        self.assertEqual(rule["2:3:10"], "naql")  # وَبِالَاخِرَةِ / وَبِٱلْأٓخِرَةِ
        self.assertEqual(rule["2:5:5"], "silat-mim")  # عَلَيْهِمُۥٓ ءَآنذَرْتَهُمْ
        self.assertEqual(self.out["rules"]["naql"], "النقل")
        self.assertEqual(rule["18:71:7"], "ya-idafa")  # مَعِي / مَعِيَ: the ya opened in Hafs, not in Warsh

    def test_the_shape(self):
        self.assertEqual(self.out["version"], "hafs-forms-v2")  # v2: the narrower Hafs stretch (2026-12-08)
        for k, (w, h, word_w, word_h, rule) in self.words.items():
            self.assertIn(rule, self.out["rules"])
            self.assertIn(word_w, w)
            self.assertIn(word_h, h)
            self.assertRegex(k, r"^\d+:\d+:\d+$")
            self.assertNotEqual(w, h)
            self.assertNotIn("|", w + h)


class QalunHafsForms(unittest.TestCase):
    """The same for Qalun's mushaf (--mushaf=qaloon): its words Hafs reads differently."""
    @classmethod
    def setUpClass(cls):
        cls.out = build(os.path.join(KFGQPC, "QaloonData_v10.json"), os.path.join(KFGQPC, "hafsData_v18.json"),
                        INVENTORY, surahs=[1, 2, 91], mushaf="qaloon")
        cls.words = cls.out["words"]

    def test_qalun_reads_malik_and_fala_as_warsh_does(self):
        self.assertEqual(self.words["1:4:1"][:2], ["مaلiكiيaومi", "مAلiكiيaومi"])
        self.assertEqual(self.words["91:15:1"][4], "farsh")

    def test_what_qalun_reads_as_hafs_is_not_listed(self):
        # يُؤْمِنُونَ keeps its hamza in Qalun, and the plural mim is read without silah in Qalun's mushaf.
        self.assertFalse(any(k.startswith("2:2:") and v[4] == "ibdal" for k, v in self.words.items()))
        self.assertFalse(any(v[4] == "silat-mim" for v in self.words.values()))

    def test_a_hamza_qalun_reads_otherwise_is_named_al_hamz_never_naql(self):
        # Qalun has no naql (but آلْآن): a hamza difference (2:61 الصَّابِينَ, Hafs ٱلصَّٰبِـِٔينَ) is الهمز.
        rules = {v[4] for v in self.words.values()}
        self.assertNotIn("naql", rules)
        self.assertIn("hamza", rules)




class WarshFormsForHafs(unittest.TestCase):
    """The mirror list, for the Hafs mushaf: each Hafs word Warsh reads differently, keyed by Hafs's numbering, the Hafs
    stretch first (what is right there) and the Warsh one second (the user's take, 2026-12-08: on Hafs, مِنَ لَمْرِ
    read the Warsh way passed)."""

    @classmethod
    def setUpClass(cls):
        cls.words = build(os.path.join(KFGQPC, "warshData_v10.json"), os.path.join(KFGQPC, "hafsData_v18.json"),
                          INVENTORY, surahs=[1, 2, 15, 45], side="hafs",
                          engine_ref=os.path.join(ROOT, "data", "raw", "tilawa-ref", "ref-v3.json"))["words"]

    def test_a_naql_keyed_by_hafs_numbering(self):
        # Hafs 45:18 مِنَ ٱلْأَمْرِ is Warsh's 45:17.
        self.assertEqual(self.words["45:18:6"], ["مiنaلءaمرiفaتaبiعهA", "مiنaلaمرiفaتaبiعهA", "لءaمرi", "لaمرi", "naql"])

    def test_the_fatiha_keeps_hafs_numbering(self):
        self.assertEqual(self.words["1:4:1"][:2], ["مAلiكiيaومi", "مaلiكiيaومi"])

    def test_a_hamza_said_in_hafs(self):
        # 2:3 يُؤْمِنُونَ (Warsh يُومِنُونَ).
        self.assertEqual(self.words["2:3:2"][2:], ["يuءمiنUنa", "يUمiنUنa", "ibdal"])

    def test_words_numbered_as_the_engine_counts_them(self):
        # 15:7: the KFGQPC text writes لَّوْمَا as one word, the engine (ref-v3) as لَّوْ مَا: تَأْتِينَا is its third.
        self.assertEqual(self.words["15:7:3"][2:4], ["تaءتIنA", "تAتIنA"])
        self.assertNotIn("15:7:2", self.words)


if __name__ == "__main__":
    unittest.main()
