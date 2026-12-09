// ExportFunctions.java — decompile named functions to a C file (Ghidra script).
//
// Usage (via analyzeHeadless -postScript ExportFunctions.java <out.c> [name ...]):
//   analyzeHeadless <projdir> ResurrectLift -import <library.dll> \
//     -postScript ExportFunctions.java <out.c> calc_add calc_tax
//
// With no names, decompiles every function in the program. Output is raw
// Ghidra pseudo-C: an agent cleans it into compilable C before resurrect.py
// proves equivalence. Never ship this output directly as the clone.

import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;

import java.io.FileWriter;
import java.io.PrintWriter;
import java.util.HashSet;
import java.util.Set;

public class ExportFunctions extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] scriptArgs = getScriptArgs();
        if (scriptArgs.length < 1) {
            println("Usage: ExportFunctions.java <out.c> [functionName ...]");
            return;
        }
        String outPath = scriptArgs[0];
        Set<String> wanted = new HashSet<>();
        for (int i = 1; i < scriptArgs.length; i++) {
            wanted.add(scriptArgs[i]);
        }

        DecompInterface decomp = new DecompInterface();
        decomp.setOptions(new ghidra.app.decompiler.DecompileOptions());
        if (!decomp.openProgram(currentProgram)) {
            println("ERROR: cannot open program for decompilation");
            return;
        }

        PrintWriter out = new PrintWriter(new FileWriter(outPath));
        out.println("/* Decompiled by ExportFunctions.java — DO NOT SHIP AS-IS. */");
        out.println("/* Clean into compilable C, then prove with resurrect.py. */");
        out.println();

        FunctionIterator funcs = currentProgram.getFunctionManager().getFunctions(true);
        int count = 0;
        while (funcs.hasNext()) {
            Function f = funcs.next();
            if (!wanted.isEmpty() && !wanted.contains(f.getName())) {
                continue;
            }
            DecompileResults res = decomp.decompileFunction(f, 60, monitor);
            if (res != null && res.getDecompiledFunction() != null) {
                out.println(res.getDecompiledFunction().getC());
                out.println();
                count++;
            } else {
                out.println("/* FAILED to decompile: " + f.getName() + " */");
            }
        }
        out.close();
        decomp.dispose();
        println("ExportFunctions: wrote " + count + " function(s) to " + outPath);
    }
}
