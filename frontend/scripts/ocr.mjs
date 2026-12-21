import {mkdir,copyFile} from "node:fs/promises";
await mkdir("public/ocr",{recursive:true});
for(const [src,file] of [
 ["tesseract.js/dist/worker.min.js","worker.min.js"],
 ["tesseract.js-core/tesseract-core-lstm.wasm.js","tesseract-core-lstm.wasm.js"],
 ["@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz","eng.traineddata.gz"]
]) await copyFile("node_modules/"+src,"public/ocr/"+file)
