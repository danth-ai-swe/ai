package vn.com.huudan.springai.text;

import org.springframework.web.bind.annotation.RestController;
import vn.com.huudan.springai.services.OpenAiService;

@RestController
public class AnswerAnyThingStreamingController {

    private final OpenAiService service;

    public AnswerAnyThingStreamingController(OpenAiService service) {
        this.service = service;
    }
}