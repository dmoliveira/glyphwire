// Optional fixture generator. Build against the pinned external Caveman tree.
// This is a component comparison. It neither runs a provider proxy nor starts a host.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"

	"github.com/JuliusBrussee/caveman/engine"
	"github.com/JuliusBrussee/caveman/engine/ccr"
	"github.com/JuliusBrussee/caveman/engine/trim2"
)

type Input struct {
	Text  string
	Query string
}

func main() {
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(make([]byte, 4096), 4<<20)
	enc := json.NewEncoder(os.Stdout)
	for in.Scan() {
		var src Input
		if err := json.Unmarshal(in.Bytes(), &src); err != nil {
			panic(err)
		}
		// Each case starts without any archive from a previous task.
		mem, err := ccr.OpenMemory()
		if err != nil {
			panic(err)
		}
		r, err := engine.New(mem, nil).Compress([]byte(src.Text), engine.Options{Mode: engine.ModeCompress, Query: src.Query})
		if err != nil {
			panic(err)
		}
		cut := trim2.Compress(src.Text, src.Query, trim2.Options{Point: "smart_max"})
		if err := enc.Encode(map[string]string{
			"engine": string(r.Output), "trim": cut.Output, "type": fmt.Sprint(r.ContentType),
		}); err != nil {
			panic(err)
		}
		mem.Close()
	}
	if err := in.Err(); err != nil {
		panic(err)
	}
}
