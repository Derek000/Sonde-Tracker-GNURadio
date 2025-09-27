
from gnuradio import blocks as gr_blocks, analog, filter as gr_filter, digital, gr
from gnuradio.filter import firdes

# Build a reusable FSK/GFSK demod chain: complex -> bits (packed)
def build_fsk_chain(samp_rate: float, dcfg):
    tb = gr.hier_block2(
        "fsk_demod",
        gr.io_signature(1, 1, gr.sizeof_gr_complex),
        gr.io_signature(1, 1, gr.sizeof_char),
    )

    # Quadrature demod
    k = (samp_rate / (2*3.141592653589793*dcfg.fsk_deviation)) if dcfg.fsk_deviation > 0 else 1.0
    quad = analog.quadrature_demod_cf(k)

    # Low-pass and symbol sync
    lpf = gr_filter.fir_filter_fff(1, firdes.low_pass(1.0, samp_rate, dcfg.baud*2, dcfg.baud, firdes.WIN_HAMMING))

    # Clock recovery (Mueller & Muller)
    omega = samp_rate / dcfg.baud
    gain_mu = 0.01
    mu = 0.5
    omega_relative_limit = 0.001
    mm = digital.clock_recovery_mm_ff(omega, gain_mu, mu, gain_mu, omega_relative_limit)

    # Binary slicer
    slicer = digital.binary_slicer_fb()

    # Pack bits
    pack = gr_blocks.unpacked_to_packed_bb(1, gr.GR_MSB_FIRST)

    tb.connect(tb, quad)
    tb.connect(quad, lpf)
    tb.connect(lpf, mm)
    tb.connect(mm, slicer)
    tb.connect(slicer, pack)
    tb.connect(pack, tb)

    return tb, pack
