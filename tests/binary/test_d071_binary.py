"""D071 generated-only model, chronology and metric verification."""
from __future__ import annotations

from dataclasses import replace
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
from ddos_detection_v2.data.binary_evaluation import BinaryMetrics, summarize_folds
from ddos_detection_v2.data.binary_ml import run_generated_estimator, sample_fit_indices, validate_matrix
from ddos_detection_v2.data.binary_sequences import Flow, build_generated_windows, refuse_real_sequences
from ddos_detection_v2.data.phase66_representation import load_contract
from run_binary_synthetic import main


class PolicyTests(unittest.TestCase):
    def flow(self, i, part="inner_fit", group="dest-1", capture="synthetic-A", fold="fold-2"):
        return Flow(fold,part,capture,group,i,10_000+i*4000,1,(0,10**7),
                    (float(i),)*59,i%2,"LDAP" if i%2 else "BENIGN")

    def test_streaming_known_answer(self):
        m=BinaryMetrics()
        m.update([.1,.5],[0,0],["BENIGN","BENIGN"])
        m.update([.4,.9,.8],[1,1,1],["LDAP","LDAP","UDP"])
        r=m.report()
        self.assertEqual(r["confusion_actual_by_predicted"],[[1,1],[1,2]])
        self.assertEqual(r["attack_recall"],2/3)
        self.assertEqual(r["benign_fpr"],.5)
        self.assertAlmostEqual(r["macro_f1"],(0.5+2/3)/2)
        self.assertEqual(r["raw_attack_recall"]["LDAP"],{"support":2,"recall":.5})
        self.assertIsNone(r["roc_auc"])

    def test_undefined_and_folds(self):
        r=BinaryMetrics().report()
        self.assertIsNone(r["macro_f1"])
        self.assertIsNone(r["attack_recall"])
        with self.assertRaises(ValueError):
            BinaryMetrics().update([1.2],[0],["BENIGN"])
        with self.assertRaises(ValueError):
            BinaryMetrics().update([.2],[1],["BENIGN"])
        base={"scope":"fixture","model_id":"ML1","representation_sha256":"id","status":"complete"}
        data=[{**base,"fold_id":i,"metrics":{"macro_f1":value}} for i,value in [(1,.1),(2,.8),(3,.6)]]
        self.assertAlmostEqual(summarize_folds(data)["primary_macro_f1_mean"],.7)
        self.assertIsNone(summarize_folds(data[:2])["primary_macro_f1_mean"])
        with self.assertRaises(ValueError):
            summarize_folds(data+data[:1])

    def test_sampling_preserves_strata_and_refuses_impossible_cap(self):
        source=[("inner_fit",l,str(i)) for i,l in enumerate(["BENIGN"]*8+["LDAP"]*12+["UDP"]*3)]
        source+=[("inner_validation","BENIGN","validation")]
        idx,support=sample_fit_indices(source,cap=10,seed=42,benign_min=3,attack_min=2)
        self.assertEqual(len(idx),10)
        self.assertTrue(all(source[i][0]=="inner_fit" for i in idx))
        self.assertGreaterEqual(support["UDP"],2)
        shuffled=list(reversed(source))
        j,_=sample_fit_indices(shuffled,cap=10,seed=42,benign_min=3,attack_min=2)
        self.assertEqual({source[i][2] for i in idx},{shuffled[i][2] for i in j})
        with self.assertRaises(ValueError):
            sample_fit_indices(source,cap=3,seed=42,benign_min=3,attack_min=2)

    def test_temporal_order_group_and_boundary_isolation(self):
        rows=[self.flow(i) for i in range(1,11)]
        rows += [self.flow(12,"embargo"),self.flow(13,"inner_validation"),self.flow(14,group="dest-2"),
                 self.flow(15,capture="synthetic-B"),self.flow(16,fold="fold-3")]
        first=list(build_generated_windows(rows,length=8))
        reverse=list(build_generated_windows(reversed(rows),length=8))
        self.assertEqual(first,reverse)
        self.assertEqual(len(first),3)
        for w in first:
            self.assertTrue(all(r.latest_completion < w.anchor.timestamp_ns for r in w.flows[:-1]))
            self.assertTrue(all(r.partition == w.anchor.partition for r in w.flows))
            self.assertEqual(w.tensor().shape,(8,59))
            self.assertEqual(float(w.tensor()[-1,0]),w.anchor.ordinal)
            self.assertEqual(w.anchor.target,w.anchor.ordinal%2)

    def test_timestamp_ambiguity_ties_and_containment(self):
        rows=[self.flow(i) for i in range(1,8)]
        target=self.flow(8)
        future=replace(self.flow(9),timestamp_ns=target.timestamp_ns-1000,duration_us=2)
        crossing=replace(self.flow(10),timestamp_ns=1,duration_us=10)
        equal=replace(self.flow(11),timestamp_ns=target.timestamp_ns,duration_us=0)
        windows=list(build_generated_windows(rows+[target,future,crossing,equal],length=8))
        chosen=next(w for w in windows if w.anchor.ordinal==8)
        self.assertTrue({9,10,11}.isdisjoint({f.ordinal for f in chosen.flows}))
        reverse_time=[replace(rows[0],duration_us=7),*rows[1:],target]
        self.assertEqual(list(build_generated_windows(reverse_time,length=8)),[])
        with self.assertRaises(PermissionError):
            refuse_real_sequences()

    def test_schema_and_closed_runner(self):
        order=load_contract(ROOT).output_order
        x=np.zeros((3,59))
        self.assertIs(validate_matrix(x,order,order),x)
        with self.assertRaises(ValueError):
            validate_matrix(x,reversed(order),order)
        with self.assertRaises(ValueError):
            validate_matrix(x,order,order,temporal=True)
        with self.assertRaises(SystemExit) as error:
            main(["--real-data","--model","ML1"])
        self.assertEqual(error.exception.code,2)


class DependencySmokeTests(unittest.TestCase):
    @unittest.skipUnless(all(importlib.util.find_spec(name) is not None for name in ("sklearn","joblib","xgboost")),
                         "isolated ML dependencies unavailable")
    def test_three_independent_ml_fixtures(self):
        with tempfile.TemporaryDirectory() as d:
            schemes = set()
            for model in ("ML1","ML2","ML3"):
                receipt=run_generated_estimator(model,Path(d)/model)
                self.assertEqual(receipt["status"],"complete")
                self.assertEqual(receipt["metrics"]["evaluated_rows"],120)
                self.assertEqual(receipt["scaler"],"standard" if model=="ML1" else "none")
                schemes.add(receipt["representation_sha256"])
            self.assertEqual(len(schemes),1)

    @unittest.skipUnless(importlib.util.find_spec("torch") is not None,"isolated Torch dependency unavailable")
    def test_both_temporal_fixtures(self):
        import torch
        from ddos_detection_v2.data.binary_dl import BinaryTemporal, DLConfig, run_generated_dl
        with tempfile.TemporaryDirectory() as d:
            for identifier in ("DL1","DL2"):
                cfg=DLConfig(identifier)
                model=BinaryTemporal(cfg)
                with self.assertRaises(ValueError):
                    model(torch.zeros((2,59,16)))
                res=run_generated_dl(cfg,Path(d)/identifier)
                self.assertGreater(res["train_steps"],0)
                self.assertGreater(res["metrics"]["evaluated_rows"],0)
                self.assertEqual(res["sequence_length"],16)
