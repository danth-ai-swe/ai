package vn.com.huudan.springai.functioncalling;

import vn.com.huudan.springai.functioncalling.StockRetrievalService.Request;
import vn.com.huudan.springai.functioncalling.StockRetrievalService.Response;

import java.util.function.Function;


public class StockRetrievalService implements Function<Request, Response> {

    @Override
    public Response apply(Request request) {
        return new Response(5000D);
    }

    public record Request(String symbol) {

    }

    public record Response(Double price) {

    }

}
